# GitHub as the scripts of the shared Mac use it, through its command line program gh, which takes the token from
# GH_TOKEN. The coordinator on Linux has one that may write, and the Mac one that may only read.
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import commands
from board import Board
from history import History
from mac_run import COMPLETED, IN_PROGRESS, MacRun
from pull_request import PullRequest
from result import read_result
from status import Status
from tests_state import TestsState

CHECK = "Checks on macOS"
TESTS = "Tests"
MAC_WORKFLOW = "actions/workflows/mac-tests.yml"
COORDINATOR = "actions/workflows/share-macs.yml"

# The ID of the GitHub App that GitHub Actions is.
ACTIONS_APP = 15368

# The head at the end of the title of a run of MAC_WORKFLOW.
HEAD = re.compile(r"[0-9a-f]{40}$")

REQUEST_SECONDS = 120
DOWNLOAD_SECONDS = 600
RESULT_FILE = "result.json"
MOST_RESULT_CHARACTERS = 10_000

# The newest open pull requests. The numbers of entries keep the cost at 2 of the 1,000 points that GitHub gives the
# tokens of all workflows of the repo per hour.
QUERY = """
query($owner: String!, $name: String!, $check: String!, $app: Int!) {
    repository(owner: $owner, name: $name) {
        pullRequests(states: OPEN, first: 40, orderBy: {field: CREATED_AT, direction: DESC}) {
            nodes {
                number isCrossRepository baseRefName headRefOid
                commits(last: 1) {
                    nodes {
                        commit {
                            status { context(name: $check) { state description targetUrl createdAt } }
                            checkSuites(last: 3, filterBy: {appId: $app}) {
                                nodes {
                                    status conclusion workflowRun { databaseId event updatedAt workflow { name } }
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
}
"""


# The repo, whose open pull requests share the Macs. Counts what it sends to each of GitHub's two APIs.
class GitHubHub:
    def __init__(self, repository: str) -> None:
        self.run_url = f"https://github.com/{repository}/actions/runs"
        self.requests = 0
        self.queries = 0
        self._repository = repository
        self._history = History(f"https://github.com/{repository}.git")

    # The newest runs that ask for a Mac, and every one that has one.
    def runs(self) -> list[MacRun]:
        lists = [self._api(f"{MAC_WORKFLOW}/runs?per_page=100{filter}")["workflow_runs"]
            for filter in ("", f"&status={IN_PROGRESS}")]
        return list({run["id"]: read_run(run) for found in lists for run in found}.values())

    # The open pull requests and which of their heads contains which.
    def board(self) -> Board:
        found = {pull_request.head: pull_request for pull_request in self.pull_requests()}
        return Board(found, self._history.below(set(found)))

    # The open pull requests without those from forks. Of several with the same head it gives the oldest.
    def pull_requests(self) -> list[PullRequest]:
        owner, name = self._repository.split("/")
        self.queries += 1
        answer = _gh("graphql", "-f", f"query={QUERY}", "-f", f"owner={owner}", "-f", f"name={name}", "-f",
            f"check={CHECK}", "-F", f"app={ACTIONS_APP}")
        nodes = answer["data"]["repository"]["pullRequests"]["nodes"]
        nodes = [node for node in nodes if node["baseRefName"].startswith("trial/161-")]
        return list({node["headRefOid"]: read_pull_request(node) for node in nodes
            if not node["isCrossRepository"]}.values())

    # What the Mac handed over for the head that it tests, as read_result gives it, or None. Only the run that the
    # status names can upload under this address.
    def result(self, found: PullRequest) -> tuple[Status, bool] | None:
        run = found.status.run
        name = f"result-{found.test_name}"

        if self.artifact(run, name) is None:
            return None

        log = self.artifact(run, f"checks-macOS-{found.test_name}.txt")

        with TemporaryDirectory() as folder:
            self.download(run, name, Path(folder))

            with open(Path(folder, RESULT_FILE), encoding="utf-8", errors="replace") as file:
                text = file.read(MOST_RESULT_CHARACTERS)

        return read_result(text, f"{self.run_url}/{run}" + (f"/artifacts/{log}" if log is not None else ""))

    # The ID of the run's artifact with the name that GitHub still has, or None.
    def artifact(self, run: int, name: str) -> int | None:
        found = self._api(f"actions/runs/{run}/artifacts?name={name}")["artifacts"]
        return max((artifact["id"] for artifact in found if not artifact["expired"]), default=None)

    # Downloads the run's artifact with the name into the folder.
    def download(self, run: int, name: str, folder: Path) -> None:
        commands.run(["gh", "run", "download", str(run), "--repo", self._repository, "--name", name, "--dir",
            str(folder)], DOWNLOAD_SECONDS)

    # Whether the run ended.
    def has_ended(self, run: int) -> bool:
        return self._api(f"actions/runs/{run}")["status"] == COMPLETED

    # Shows the status at the head.
    def show(self, head: str, status: Status) -> None:
        self._write(f"{head} shows {status.state}: {status.description} {status.url}", f"statuses/{head}", "-f",
            f"state={status.state}", "-f", f"context={CHECK}", "-f", f"description={status.description}", "-f",
            f"target_url={status.url}")

    # Cancels the run, which waits for a Mac that no head needs.
    def cancel(self, run: int) -> None:
        self._write(f"canceled run {run}, which waited for a Mac", f"actions/runs/{run}/cancel")

    # Asks for a Mac for the head: runs its ended request again, whose start and end start the coordinator, and starts
    # a new one when GitHub refuses that, as it does after 50 times or 30 days. The start and the end of that one start
    # no workflow, because the token of a workflow made it, so the schedule of the coordinator finds its Mac.
    def ask(self, head: str, request: MacRun | None) -> None:
        text = f"asked for a Mac for {head}"

        if request is None or not self._write(f"{text} again", f"actions/runs/{request.id}/rerun"):
            self._start(text, MAC_WORKFLOW, "-f", f"inputs[head]={head}")

    # Starts the next run of the coordinator, which waits for the end of this one.
    def start_next(self) -> None:
        self._start("started the next coordinator", COORDINATOR)

    # Starts a run of the workflow on the default branch, with the further fields, and prints the text.
    def _start(self, text: str, workflow: str, *fields: str) -> None:
        self._write(text, f"{workflow}/dispatches", "-f", f"ref={self._api('')['default_branch']}", *fields)

    # Posts the fields to the path within the repo, and returns whether GitHub took them. Prints the text or a warning.
    def _write(self, text: str, path: str, *fields: str) -> bool:
        try:
            self._api("-X", "POST", path, *fields)
            print(f"Done: {text}", flush=True)
            return True
        except subprocess.SubprocessError as refusal:
            print(f"::warning::Not done: {text}: {refusal.stderr}", flush=True)
            return False

    # The answer of the repo's REST API to the arguments of gh api: the path within the repo, before it -X and a method
    # when it is not GET, and after it the fields.
    def _api(self, *arguments: str):
        place = 2 if arguments[0] == "-X" else 0
        path = f"repos/{self._repository}/{arguments[place]}".rstrip("/")
        self.requests += 1
        return _gh(*arguments[:place], path, *arguments[place + 1:])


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
    is_asked_for = run["event"] == "workflow_dispatch" or run["run_attempt"] > 1
    return MacRun(run["id"], head[0] if head else "", run["status"], _seconds(run["run_started_at"]), is_asked_for)


# The pull request that GraphQL gives as the node.
def read_pull_request(node: dict) -> PullRequest:
    commit = node["commits"]["nodes"][0]["commit"]
    shown = (commit["status"] or {}).get("context")
    suites = [suite for suite in commit["checkSuites"]["nodes"] if suite["workflowRun"]
        and suite["workflowRun"]["event"] == "pull_request" and suite["workflowRun"]["workflow"]["name"] == TESTS]
    newest = max(suites, key=lambda suite: suite["workflowRun"]["databaseId"], default=None)
    status = Status.read(shown["state"].lower(), shown["description"] or "", shown["targetUrl"] or "",
        _seconds(shown["createdAt"])) if shown else Status()
    return PullRequest(node["number"], node["headRefOid"], node["baseRefName"],
        newest["workflowRun"]["databaseId"] if newest else 0, tests_state(newest),
        _seconds(newest["workflowRun"]["updatedAt"]) if newest else 0, status)


# The seconds since 1970 of the time as GitHub writes it.
def _seconds(moment: str) -> float:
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