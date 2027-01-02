# GitHub as the scripts of the shared Mac use it, through its command line program gh, which takes the token from
# GH_TOKEN. The coordinator on Linux has one that may write, and the Mac one that may only read.
import json
import re
import subprocess
from datetime import datetime
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory

import commands
from artifacts import log_name, result_name
from checks import ENCODING, print_warning
from coordinator_hub import CoordinatorHub
from mac_hub import MacHub
from mac_run import COMPLETED, IN_PROGRESS, MacRun
from pull_request import PullRequest
from result import RESULT_FILE, read_result
from status import Status
from tests_state import TestsState

CHECK = "Checks on macOS"
TESTS = "Tests"
MAC_WORKFLOW = "actions/workflows/mac-tests.yml"
COORDINATOR = "actions/workflows/share-macs.yml"

# The event of a start by hand, and all events that start MAC_WORKFLOW. GitHub lists a run by the path of its file
# alone, so a run of a fork or of a push to a trial branch stands in the same list. A start by hand can name another
# branch than the default one, and GitHub then runs the file of that branch.
BY_HAND = "workflow_dispatch"
EVENTS = ("workflow_run", BY_HAND)

# How a run ended whose only job the condition in MAC_WORKFLOW left out, such as one that a fork caused.
SKIPPED = "skipped"

# The head at the end of the title of a run of MAC_WORKFLOW.
HEAD = re.compile(r"[0-9a-f]{40}$")

REQUEST_SECONDS = 120
DOWNLOAD_SECONDS = 600
MOST_RESULT_CHARACTERS = 10_000

# The open pull requests of each branch of this repo. Those of forks have their branches elsewhere, so their number
# changes nothing here. gh asks for page after page through endCursor.
BRANCHES_QUERY = """
query($owner: String!, $name: String!, $endCursor: String) {
    repository(owner: $owner, name: $name) {
        refs(refPrefix: "refs/heads/", first: 100, after: $endCursor) {
            pageInfo { hasNextPage endCursor }
            nodes { associatedPullRequests(states: OPEN, first: 5) { nodes { id } } }
        }
    }
}
"""

# What the Macs must know about the pull requests. With BRANCHES_QUERY it takes about 3 of the 1,000 points that GitHub
# gives the tokens of all workflows of the repo per hour. The push of a check suite is null when a fork caused it, also
# at a commit of ours that a fork uses again. The App with the ID 15368 is GitHub Actions.
DETAILS_QUERY = """
query($ids: [ID!]!, $check: String!) {
    nodes(ids: $ids) {
        ... on PullRequest {
            number isCrossRepository baseRefName headRefOid
            commits(last: 1) {
                nodes {
                    commit {
                        status { context(name: $check) { state description targetUrl createdAt } }
                        checkSuites(last: 10, filterBy: {appId: 15368}) {
                            nodes {
                                status conclusion push { nextSha }
                                workflowRun { databaseId event updatedAt workflow { name } }
                                checkRuns(first: 1,
                                    filterBy: {checkType: LATEST, conclusions: [FAILURE, TIMED_OUT]}) {
                                    totalCount
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
"""


# The repo, whose open pull requests share the Macs.
class GitHubHub(MacHub, CoordinatorHub):
    # Takes the name of the repo, such as owner/repo.
    def __init__(self, repository: str) -> None:
        self.run_url = f"https://github.com/{repository}/actions/runs"
        self._repository = repository

    # The newest runs that ask for a Mac, and every one in progress: those of the default branch that one of EVENTS
    # started and GitHub did not skip.
    def runs(self) -> list[MacRun]:
        lists = [self._read(f"{MAC_WORKFLOW}/runs?per_page=100{state}")["workflow_runs"]
            for state in ("", f"&status={IN_PROGRESS}")]
        return list({run["id"]: read_run(run) for listed in lists for run in listed
            if run["event"] in EVENTS and run["head_branch"] == self._default_branch
            and run["conclusion"] != SKIPPED}.values())

    # The run of MAC_WORKFLOW with the ID.
    def run(self, run: int) -> MacRun:
        return read_run(self._read(f"actions/runs/{run}"))

    # The open pull requests of this repo's branches. Of several with the same head it gives the oldest.
    def pull_requests(self) -> list[PullRequest]:
        ids = self._pull_request_ids()

        if not ids:
            return []

        answer = _gh("graphql", *_flags(f"query={DETAILS_QUERY}", f"check={CHECK}", *(f"ids[]={each}" for each in ids)))
        nodes = sorted(answer["data"]["nodes"], key=lambda node: node["number"], reverse=True)
        return list({node["headRefOid"]: read_pull_request(node) for node in nodes
            if not node["isCrossRepository"]}.values())

    # The IDs of the open pull requests of this repo's branches.
    def _pull_request_ids(self) -> list[str]:
        owner, name = self._repository.split("/")
        pages = _gh("graphql", "--paginate", "--slurp",
            *_flags(f"query={BRANCHES_QUERY}", f"owner={owner}", f"name={name}"))
        return [node["id"] for page in pages for branch in page["data"]["repository"]["refs"]["nodes"]
            for node in branch["associatedPullRequests"]["nodes"]]

    # Whether the Mac handed a result over for the head that it tests.
    def has_result(self, pull_request: PullRequest) -> bool:
        return self.artifact(pull_request.status.run, result_name(pull_request.test_name)) is not None

    # What the Mac handed over for the head that it tests, as read_result gives it, or None. Only the run that the
    # status names can upload under this address.
    def result(self, pull_request: PullRequest) -> tuple[Status, bool] | None:
        if not self.has_result(pull_request):
            return None

        run = pull_request.status.run
        name = result_name(pull_request.test_name)
        log = self.artifact(run, log_name(pull_request.test_name))

        with TemporaryDirectory() as folder:
            self.download(run, name, Path(folder))

            with open(Path(folder, RESULT_FILE), encoding=ENCODING, errors="replace") as file:
                text = file.read(MOST_RESULT_CHARACTERS)

        return read_result(text, f"{self.run_url}/{run}" + (f"/artifacts/{log}" if log is not None else ""))

    # The ID of the run's artifact with the name that GitHub still has, or None.
    def artifact(self, run: int, name: str) -> int | None:
        listed = self._read(f"actions/runs/{run}/artifacts?name={name}")["artifacts"]
        return max((artifact["id"] for artifact in listed if not artifact["expired"]), default=None)

    # Downloads the run's artifact with the name into the folder.
    def download(self, run: int, name: str, folder: Path) -> None:
        commands.run(["gh", "run", "download", str(run), "--repo", self._repository, "--name", name, "--dir",
            str(folder)], DOWNLOAD_SECONDS)

    # Whether the job of the run got a machine.
    def has_machine(self, run: int) -> bool:
        return any(job["runner_id"] for job in self._read(f"actions/runs/{run}/jobs")["jobs"])

    # Whether the run ended.
    def has_ended(self, run: int) -> bool:
        return self._read(f"actions/runs/{run}")["status"] == COMPLETED

    # Shows the status at the head.
    def show(self, head: str, status: Status) -> None:
        self._post(f"{head} shows {status.state}: {status.description} {status.url}", f"statuses/{head}",
            f"state={status.state}", f"context={CHECK}", f"description={status.description}",
            f"target_url={status.url}")

    # Cancels the run, which waits for a Mac that no head needs.
    def cancel(self, run: int) -> None:
        self._post(f"canceled run {run}, which waited for a Mac", f"actions/runs/{run}/cancel")

    # Asks for a Mac for the head: runs its ended request again, and starts a new one when GitHub refuses that, as it
    # does after 50 times or 30 days.
    def ask(self, head: str, request: MacRun | None) -> None:
        text = f"asked for a Mac for {head}"

        if request is not None:
            try:
                self._post(f"{text} again", f"actions/runs/{request.id}/rerun")
                return
            except subprocess.SubprocessError as refusal:
                print_warning(f"Run {request.id} cannot run again, so a new one takes its place: {refusal}")

        self._start(text, MAC_WORKFLOW, f"inputs[head]={head}")

    # Starts the next run of the coordinator, which waits for the end of this one.
    def start_next(self) -> None:
        self._start("started the next coordinator", COORDINATOR)

    # The name of the default branch, for which the hub asks GitHub once.
    @cached_property
    def _default_branch(self) -> str:
        return self._read("")["default_branch"]

    # Starts a run of the workflow on the default branch, with the further fields, and prints the text.
    def _start(self, text: str, workflow: str, *fields: str) -> None:
        self._post(text, f"{workflow}/dispatches", f"ref={self._default_branch}", *fields)

    # What GitHub's REST API gives at the path within the repo.
    def _read(self, path: str):
        return _gh(self._address(path))

    # Posts the fields to the path within the repo, and prints the text once GitHub took them.
    def _post(self, text: str, path: str, *fields: str) -> None:
        _gh("-X", "POST", self._address(path), *_flags(*fields))
        print(f"Done: {text}", flush=True)

    # The path within GitHub's REST API of the one within the repo.
    def _address(self, path: str) -> str:
        return f"repos/{self._repository}/{path}".rstrip("/")


# The arguments with which gh sends the fields, each a name, an equals sign and a value.
def _flags(*fields: str) -> list[str]:
    return [argument for field in fields for argument in ("-f", field)]


# The JSON that gh api prints for the arguments, or None when it prints nothing.
def _gh(*arguments: str):
    answer = commands.run(["gh", "api", *arguments], REQUEST_SECONDS, is_refusal)
    return json.loads(answer) if answer.strip() else None


# Whether GitHub refused a request for good, and not because of too many requests.
def is_refusal(failure: Exception) -> bool:
    text = str(failure.stderr)
    return re.search(r"HTTP 4\d\d", text) is not None and "rate limit" not in text.lower()


# The run of MAC_WORKFLOW that GitHub lists. A run whose title names no head asks for none.
def read_run(run: dict) -> MacRun:
    head = HEAD.search(run["display_title"])
    is_asked_for = run["event"] == BY_HAND or run["run_attempt"] > 1
    return MacRun(run["id"], head[0] if head else "", run["status"], read_time(run["run_started_at"]), is_asked_for)


# Whether the check suite is a Tests run that a branch of this repo started for its pull request.
def is_own_tests_run(suite: dict) -> bool:
    run = suite["workflowRun"]
    return bool(run and suite["push"]) and run["event"] == "pull_request" and run["workflow"]["name"] == TESTS


# The pull request that GraphQL gives as the node.
def read_pull_request(node: dict) -> PullRequest:
    commit = node["commits"]["nodes"][0]["commit"]
    shown = (commit["status"] or {}).get("context")
    newest = max(filter(is_own_tests_run, commit["checkSuites"]["nodes"]),
        key=lambda suite: suite["workflowRun"]["databaseId"], default=None)
    status = Status.read(shown["state"].lower(), shown["description"] or "", shown["targetUrl"] or "",
        read_time(shown["createdAt"])) if shown else Status()
    return PullRequest(node["number"], node["headRefOid"], node["baseRefName"],
        newest["workflowRun"]["databaseId"] if newest else 0, tests_state(newest),
        read_time(newest["workflowRun"]["updatedAt"]) if newest else 0, status)


# The seconds since 1970 of the time as GitHub writes it.
def read_time(moment: str) -> float:
    return datetime.fromisoformat(moment.replace("Z", "+00:00")).timestamp()


# The state of the Tests run whose check suite GraphQL gives, if any.
def tests_state(suite: dict | None) -> TestsState:
    if suite is None:
        return TestsState.MISSING

    if suite["checkRuns"]["totalCount"]:
        return TestsState.RED

    if suite["status"] != "COMPLETED":
        return TestsState.RUNNING

    return {"SUCCESS": TestsState.GREEN, "CANCELLED": TestsState.CANCELED}.get(suite["conclusion"], TestsState.RED)