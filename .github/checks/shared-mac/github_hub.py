# GitHub as the scripts of the shared Mac use it, through its command line program gh and git. gh takes the token from
# GH_TOKEN. The Linux side has one that may write, and the Mac one that may only read.
import json
import re
import subprocess
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import commands
from entry import Entry
from head_logs import PREFIX, HeadLogs
from kind import Kind
from mac_request import COMPLETED, QUEUED, WITHDRAWN, MacRequest
from pull_request import PullRequest
from result import read_result
from snapshot import RESULTS, Snapshot
from status import Status
from task import Task
from tests_state import TestsState

CHECK = "Checks on macOS"
TESTS = "Tests"
WORKFLOW = "mac-tests.yml"

# The ID of the GitHub App that GitHub Actions is, and the name under which its token acts.
ACTIONS_APP = 15368
ACTIONS_ACTOR = "github-actions[bot]"

# The annotation of a job for which GitHub had no Mac.
NO_MAC = "The job was not acquired by Runner"

# What GitHub answers to a second reference with a name that exists.
EXISTS = "Reference already exists"

# The head at the end of the title of a run of WORKFLOW.
HEAD = re.compile(r"[0-9a-f]{40}$")

REQUEST_SECONDS = 120
DOWNLOAD_SECONDS = 600
RESULT_FILE = "result.json"
MOST_RESULT_CHARACTERS = 10_000
PAGE_RUNS = 100

# What a pull request is read from, all open ones at once or one by its number. The numbers of entries keep the cost of
# all at 3 of the 1,000 points that GitHub gives the tokens of all workflows of the repo per hour.
FIELDS = """
fragment fields on PullRequest {
    number state isDraft isCrossRepository baseRefName headRefOid
    commits(last: 1) {
        nodes {
            commit {
                oid
                status { context(name: $check) { state description targetUrl } }
                checkSuites(last: 5, filterBy: {appId: $app}) {
                    nodes {
                        status conclusion workflowRun { databaseId event updatedAt workflow { name } }
                        checkRuns(first: 1, filterBy: {checkType: LATEST, conclusions: [FAILURE, TIMED_OUT]}) {
                            totalCount
                        }
                    }
                }
            }
        }
    }
}
"""
ALL_OPEN = FIELDS + """
query($owner: String!, $name: String!, $check: String!, $app: Int!) {
    repository(owner: $owner, name: $name) {
        pullRequests(states: OPEN, first: 40, orderBy: {field: CREATED_AT, direction: DESC}) { nodes { ...fields } }
    }
}
"""
ONE = FIELDS + """
query($owner: String!, $name: String!, $check: String!, $app: Int!, $number: Int!, $run: URI!) {
    repository(owner: $owner, name: $name) { pullRequest(number: $number) { ...fields } }
    resource(url: $run) {
        ... on WorkflowRun {
            checkSuite { checkRuns(first: 1, filterBy: {checkType: LATEST}) { nodes { status } } }
        }
    }
}
"""
OPEN = "OPEN"
IN_PROGRESS = "IN_PROGRESS"


# The repo, whose open pull requests share the Macs. Keeps a copy of the logs and the branches in the folder, and counts
# what it sends to each of GitHub's two APIs. Reads the number of pages of the runs of WORKFLOW, newest first, and the
# run of the Mac that it serves, if any, however old that is.
class GitHubHub:
    def __init__(self, repository: str, folder: Path, pages: int = 1, served_run: int | None = None) -> None:
        url = f"https://github.com/{repository}"
        self.run_url = f"{url}/actions/runs"
        self.requests = 0
        self.queries = 0
        self._repository = repository
        self._pages = pages
        self._served_run = served_run
        self._logs = HeadLogs(f"{url}.git", folder)

    # What GitHub says now. Reads the runs before the pull requests, so that each request belongs to a head that is
    # known, and before the logs, so that the logs hold all that was written for a job whose run ended. Of several pull
    # requests with the same head it holds one, first of all one that the Macs test.
    def snapshot(self) -> Snapshot:
        runs = self._newest_runs()
        nodes = self._graphql(ALL_OPEN)["repository"]["pullRequests"]["nodes"]
        nodes = [node for node in nodes if node["baseRefName"].startswith("trial/161-")]
        self._logs.fetch(with_branches=True)
        logs = self._logs.read()
        known = self._logs.branch_heads()
        working = {log[-1].run for log in logs.values() if log[-1].kind in (Kind.TAKEN, Kind.ENDED)}
        listed = {run["id"] for run in runs}
        runs += [self._api(f"actions/runs/{run}") for run in sorted((working | {self._served_run}) - listed - {None})]
        requests = _requests(runs)
        nodes.sort(key=lambda node: (node["isCrossRepository"], node["isDraft"], node["number"]), reverse=True)
        by_head = {node["headRefOid"]: node for node in nodes
            if node["isCrossRepository"] or node["headRefOid"] in known}
        pull_requests = tuple(_read(node, self._with_cause(requests.get(head), logs.get(head, ())))
            for head, node in by_head.items())
        inside = {found.head: found for found in pull_requests if not found.is_fork}
        below = {head: tuple(inside[lower] for lower in self._logs.below(head, inside)) for head in inside}
        live_jobs = frozenset((run["id"], run["run_attempt"]) for run in runs if run["status"] != COMPLETED)
        waiting_runs = frozenset(run["id"] for run in runs if run["status"] == QUEUED)
        return Snapshot(pull_requests, logs, below, live_jobs, waiting_runs)

    # The newest runs of WORKFLOW. A run that is run again keeps its place in GitHub's list, so an old one that works
    # may be missing.
    def _newest_runs(self) -> list[dict]:
        runs = []

        for page in range(1, self._pages + 1):
            found = self._api(f"actions/workflows/{WORKFLOW}/runs?per_page={PAGE_RUNS}&page={page}")["workflow_runs"]
            runs += found

            if len(found) < PAGE_RUNS:
                break

        return runs

    # What GitHub says now about the pull request of the task, the Mac that has it and the results of the pull requests
    # below, given by number and head. The snapshot holds no requests for a Mac.
    def look(self, task: Task, lower: list[tuple[int, str]]) -> Snapshot:
        answer = self._graphql(ONE, "-F", f"number={task.entry.number}", "-f", f"run={self.run_url}/{task.entry.run}")
        node = answer["repository"]["pullRequest"]
        jobs = answer["resource"]["checkSuite"]["checkRuns"]["nodes"]
        found = (_read(node, None),) if node["state"] == OPEN else ()
        below = {task.head: tuple(PullRequest(number, head) for number, head in lower)}
        live_jobs = frozenset({task.entry.job} if any(job["status"] == IN_PROGRESS for job in jobs) else ())
        return Snapshot(found, self.logs(), below, live_jobs, frozenset())

    # The logs as they are now. This takes no request of the API.
    def logs(self) -> dict[str, tuple[Entry, ...]]:
        self._logs.fetch()
        return self._logs.read()

    # The result that the Mac handed over for the task, or None. Takes only what the run of the task uploaded after it
    # got the head.
    def result(self, task: Task) -> Entry | None:
        run = task.entry.run

        if self.artifact(run, task.result_name, task.entry.written) is None:
            return None

        log = self.artifact(run, task.log_name, task.entry.written)

        with TemporaryDirectory() as folder:
            self.download(run, task.result_name, Path(folder))

            with open(Path(folder, RESULT_FILE), encoding="utf-8", errors="replace") as file:
                text = file.read(MOST_RESULT_CHARACTERS)

        return read_result(text, f"{self.run_url}/{run}" + (f"/artifacts/{log}" if log is not None else ""))

    # The ID of the run's artifact with the name that was uploaded after the time and that GitHub still has, or None.
    def artifact(self, run: int, name: str, since: float = 0) -> int | None:
        found = self._api(f"actions/runs/{run}/artifacts?name={name}")["artifacts"]
        return max((artifact["id"] for artifact in found
            if not artifact["expired"] and _seconds(artifact["created_at"]) >= int(since)), default=None)

    # Downloads the run's artifact with the name into the folder.
    def download(self, run: int, name: str, folder: Path) -> None:
        commands.run(["gh", "run", "download", str(run), "--repo", self._repository, "--name", name, "--dir",
            str(folder)], DOWNLOAD_SECONDS)

    # Whether the run ended.
    def has_ended(self, run: int) -> bool:
        return self._api(f"actions/runs/{run}")["status"] == COMPLETED

    # Writes the entry at the place of the log with the name, and returns whether this call wrote it. GitHub creates a
    # reference only when none has its name, so one of several calls for the same place succeeds. A call whose answer
    # got lost finds its own entry there when it is repeated.
    def append(self, name: str, place: int, entry: Entry) -> bool:
        blob = self._api("-X", "POST", "git/blobs", "-f", f"content={entry.to_json()}", "-f", "encoding=utf-8")["sha"]
        reference = f"{PREFIX}{name}/{place}"

        try:
            self._api("-X", "POST", "git/refs", "-f", f"ref={reference}", "-f", f"sha={blob}")
            return True
        except subprocess.CalledProcessError as refusal:
            if EXISTS not in refusal.stderr:
                raise

        return self._api(reference.replace("refs/", "git/ref/", 1))["object"]["sha"] == blob

    # Deletes each log that is neither that of a pull request's head nor the last word of a job that goes on.
    def forget_old_logs(self, snapshot: Snapshot) -> None:
        heads = {pull_request.head for pull_request in snapshot.pull_requests}

        for name, entries in snapshot.logs.items():
            if name not in heads and entries[-1].job not in snapshot.live_jobs:
                for place in range(len(entries), 0, -1):
                    self._api("-X", "DELETE", f"git/{PREFIX}{name}/{place}")

    # Shows the status at the head.
    def show(self, head: str, status: Status) -> None:
        self._api("-X", "POST", f"statuses/{head}", "-f", f"state={status.state}", "-f", f"context={CHECK}", "-f",
            f"description={status.description}", "-f", f"target_url={status.url}")
        print(f"{head} shows {status.state}: {status.description} {status.url}", flush=True)

    # Cancels the run when it still waits for a Mac. GitHub refuses it when another job did the same a moment before.
    def cancel(self, run: int) -> None:
        if self._api(f"actions/runs/{run}")["status"] != QUEUED:
            return

        try:
            self._api("-X", "POST", f"actions/runs/{run}/cancel")
            print(f"Canceled run {run}, which waited for a Mac that no head needs.", flush=True)
        except subprocess.CalledProcessError as refusal:
            print(f"GitHub did not cancel run {run}: {refusal.stderr.strip()}", flush=True)

    # Asks for a Mac for the head by running its ended request again. GitHub refuses that after a month, and the head
    # then waits for the Mac of another one. A new run that the token starts would start no serve-mac.yml.
    def ask(self, head: str, request: MacRequest) -> None:
        try:
            self._api("-X", "POST", f"actions/runs/{request.run}/rerun")
            print(f"Ran run {request.run} again, which asks for a Mac for {head}.", flush=True)
        except subprocess.CalledProcessError as refusal:
            print(f"::warning::GitHub did not run run {request.run} again: {refusal.stderr.strip()}", flush=True)

    # The request of the head with the log, with the conclusion WITHDRAWN when GitHub had no Mac for it. GitHub may call
    # such a run failed, and only the annotation of its job tells the cause. Asks for that only when the run counts as
    # failed and the head has no result, because the cause matters for no other.
    def _with_cause(self, request: MacRequest | None, log: tuple[Entry, ...]) -> MacRequest | None:
        has_result = bool(log) and log[-1].kind in RESULTS

        if request is None or not request.has_failed or has_result:
            return request

        jobs = self._api(f"actions/runs/{request.run}/jobs")["jobs"]
        messages = [annotation["message"] for job in jobs
            for annotation in self._api(f"check-runs/{job['id']}/annotations")]
        is_withdrawn = any(NO_MAC in message for message in messages)
        return replace(request, conclusion=WITHDRAWN) if is_withdrawn else request

    # What GraphQL gives for the query with the further fields.
    def _graphql(self, query: str, *fields: str) -> dict:
        owner, name = self._repository.split("/")
        self.queries += 1
        return _gh("graphql", "-f", f"query={query}", "-f", f"owner={owner}", "-f", f"name={name}", "-f",
            f"check={CHECK}", "-F", f"app={ACTIONS_APP}", *fields)["data"]

    # The answer of the repo's REST API to the arguments of gh api: the path within the repo, before it -X and a method
    # when it is not GET, and after it the fields.
    def _api(self, *arguments: str):
        place = 2 if arguments[0] == "-X" else 0
        path = f"repos/{self._repository}/{arguments[place]}"
        self.requests += 1
        return _gh(*arguments[:place], path, *arguments[place + 1:])


# The JSON that gh api prints for the arguments, or None when it prints nothing.
def _gh(*arguments: str):
    answer = commands.run(["gh", "api", *arguments], REQUEST_SECONDS, _is_refusal)
    return json.loads(answer) if answer.strip() else None


# Whether GitHub refused a request for good, and not because of too many requests.
def _is_refusal(failure: Exception) -> bool:
    text = str(failure.stderr)
    return re.search(r"HTTP 4\d\d", text) is not None and "rate limit" not in text.lower()


# The pull request that GraphQL gives as the node, with the request of its head.
def _read(node: dict, request: MacRequest | None) -> PullRequest:
    head = node["headRefOid"]
    commit = next((found["commit"] for found in node["commits"]["nodes"] if found["commit"]["oid"] == head), {})
    shown = (commit.get("status") or {}).get("context")
    suites = [suite for suite in commit.get("checkSuites", {}).get("nodes", []) if suite["workflowRun"]
        and suite["workflowRun"]["event"] == "pull_request" and suite["workflowRun"]["workflow"]["name"] == TESTS]
    newest = max(suites, key=lambda suite: suite["workflowRun"]["databaseId"], default=None)
    run = newest["workflowRun"] if newest else {"databaseId": 0, "updatedAt": "1970-01-01T00:00:00Z"}
    status = Status(shown["state"].lower(), shown["description"] or "", shown["targetUrl"] or "") if shown else None
    return PullRequest(node["number"], head, node["baseRefName"], node["isDraft"], node["isCrossRepository"],
        run["databaseId"], _tests_state(newest), _seconds(run["updatedAt"]), request, status)


# The newest request of each head among the runs of WORKFLOW, without those whose job was skipped. A head whose request
# is older than the listed runs counts as one without a request.
def _requests(runs: list[dict]) -> dict[str, MacRequest]:
    newest = {}

    for run in sorted(runs, key=lambda run: run["id"]):
        head = HEAD.search(run["display_title"])

        if head and run["conclusion"] != "skipped":
            newest[head[0]] = _request(run)

    return newest


# The request that the run of WORKFLOW is. A person asked for it who ran it again or started it for a head.
def _request(run: dict) -> MacRequest:
    is_by_hand = run["triggering_actor"]["login"] != ACTIONS_ACTOR and (run["run_attempt"] > 1
        or run["event"] == "workflow_dispatch")
    return MacRequest(run["id"], run["status"], run["conclusion"] or "", _seconds(run["run_started_at"]), is_by_hand)


# The seconds since 1970 of the time as GitHub writes it.
def _seconds(moment: str) -> float:
    return datetime.fromisoformat(moment.replace("Z", "+00:00")).timestamp()


# The state of the Tests run whose check suite GraphQL gives, if any.
def _tests_state(suite: dict | None) -> TestsState:
    if suite is None:
        return TestsState.MISSING

    if suite["checkRuns"]["totalCount"]:
        return TestsState.RED

    if suite["status"] != "COMPLETED":
        return TestsState.RUNNING

    return {"SUCCESS": TestsState.GREEN, "CANCELLED": TestsState.CANCELED}.get(suite["conclusion"], TestsState.RED)