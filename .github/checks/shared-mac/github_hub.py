# GitHub as the scripts of the shared Mac use it, through its command line program gh and git.
import json
import os
import re
import subprocess
import time
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from entry import Entry
from head_logs import PREFIX, HeadLogs
from kind import Kind
from mac_request import CANCELED, COMPLETED, QUEUED, SUCCESS, WITHDRAWN, MacRequest
from pull_request import PullRequest
from snapshot import RESULTS, Snapshot
from status import Status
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

TRIES = 3
TRY_AGAIN_SECONDS = 10
REQUEST_SECONDS = 120
DOWNLOAD_SECONDS = 600

# What a pull request is read from, all open ones at once or one by its number. The numbers of entries keep the cost of
# all at 3 of the 1,000 points that GitHub gives the token of a workflow per hour.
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
                        status conclusion workflowRun { databaseId event workflow { name } }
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
query($owner: String!, $name: String!, $check: String!, $app: Int!, $base: String!) {
    repository(owner: $owner, name: $name) {
        pullRequests(states: OPEN, baseRefName: $base, first: 40, orderBy: {field: CREATED_AT, direction: DESC}) {
            nodes { ...fields }
        }
    }
}
"""
ONE = FIELDS + """
query($owner: String!, $name: String!, $check: String!, $app: Int!, $number: Int!) {
    repository(owner: $owner, name: $name) { pullRequest(number: $number) { ...fields } }
}
"""
OPEN = "OPEN"


# The repo, in which the pull requests into the base branch share the Macs. Keeps a copy of the logs and the branches in
# the folder. Hands the token to gh alone.
class GitHubHub:
    def __init__(self, repository: str, base: str, folder: Path, token: str) -> None:
        url = f"https://github.com/{repository}"
        self.run_url = f"{url}/actions/runs"
        self._repository = repository
        self._base = base
        self._token = token
        self._logs = HeadLogs(f"{url}.git", folder)

    # What GitHub says now. Reads the runs before the pull requests, so that each request belongs to a head that is
    # known, and before the logs, so that the logs hold all that a job wrote whose run ended.
    def snapshot(self) -> Snapshot:
        runs = self._api(f"actions/workflows/{WORKFLOW}/runs?per_page=100")["workflow_runs"]
        requests = _requests(runs)
        nodes = self._open_pull_requests()
        self._logs.fetch()
        logs = self._logs.read()
        known = self._logs.branch_heads()
        heads = [(node, node["headRefOid"]) for node in nodes]
        pull_requests = tuple(self._read(node, self._with_cause(requests.get(head), logs.get(head, ())))
            for node, head in heads if node["isCrossRepository"] or head in known)
        inside = {found.head: found for found in pull_requests if not found.is_fork}
        below = {head: tuple(inside[lower] for lower in self._logs.below(head, inside, self._base)) for head in inside}
        takers = {logs[head][-1].job for head in inside if head in logs and logs[head][-1].kind is Kind.TAKEN}
        live_jobs = frozenset(job for job in takers if not self._has_ended(job, runs))
        waiting_runs = frozenset(run["id"] for run in runs if run["status"] == QUEUED)
        return Snapshot(pull_requests, logs, below, live_jobs, waiting_runs)

    # What GitHub says now about the one pull request and the results of the ones below it, given by number and head.
    # This costs two requests, so that a job can look often during a test. Holds no requests and no jobs.
    def look(self, number: int, lower: list[tuple[int, str]]) -> Snapshot:
        node = self._graphql(ONE, "-F", f"number={number}")["pullRequest"]
        self._logs.fetch()
        is_known = node["state"] == OPEN and node["baseRefName"] == self._base
        found = (self._read(node, None),) if is_known else ()
        below = {pull_request.head: tuple(PullRequest(below_number, head) for below_number, head in lower)
            for pull_request in found}
        return Snapshot(found, self._logs.read(), below, frozenset(), frozenset())

    # Downloads the artifact with the name of the run into the folder, and returns whether it is there.
    def download(self, run: int, name: str, folder: Path) -> bool:
        command = ["gh", "run", "download", str(run), "--repo", self._repository, "--name", name, "--dir", str(folder)]
        return subprocess.run(command, env=self._environment(), timeout=DOWNLOAD_SECONDS).returncode == 0

    # Writes the entry at the place of the head's log, and returns whether this call wrote it. GitHub creates a
    # reference only when none has its name, so one of several calls for the same place succeeds. A call whose answer
    # got lost finds its own entry there when it is repeated.
    def append(self, head: str, place: int, entry: Entry) -> bool:
        blob = self._api("-X", "POST", "git/blobs", "-f", f"content={entry.to_json()}", "-f", "encoding=utf-8")["sha"]
        reference = f"{PREFIX}{head}/{place}"

        try:
            self._api("-X", "POST", "git/refs", "-f", f"ref={reference}", "-f", f"sha={blob}")
            return True
        except subprocess.CalledProcessError as refusal:
            if EXISTS not in refusal.stderr:
                raise

        return self._api(reference.replace("refs/", "git/ref/", 1))["object"]["sha"] == blob

    # Deletes the logs of all heads but the given ones and those that a job still tests.
    def forget_all_but(self, heads: set[str]) -> None:
        for head, entries in self._logs.read().items():
            if head not in heads and (entries[-1].kind is not Kind.TAKEN or self._has_ended(entries[-1].job, [])):
                for place in range(len(entries), 0, -1):
                    self._api("-X", "DELETE", f"git/{PREFIX}{head}/{place}")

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

    # Asks for a Mac for the head: runs its ended request again, or starts a run of WORKFLOW when it has none or GitHub
    # refuses, which it does after 50 times. Only a run that is run again starts rerun-unstarted.yml at its end, because
    # GitHub starts nothing after a run that the token of a workflow dispatched.
    def ask(self, head: str, request: MacRequest | None) -> None:
        if request is not None:
            try:
                self._api("-X", "POST", f"actions/runs/{request.run}/rerun")
                print(f"Ran run {request.run} again, which asks for a Mac for {head}.", flush=True)
                return
            except subprocess.CalledProcessError as refusal:
                print(f"GitHub did not run run {request.run} again: {refusal.stderr.strip()}", flush=True)

        self._api("-X", "POST", f"actions/workflows/{WORKFLOW}/dispatches", "-f", f"ref={self._base}", "-f",
            f"inputs[head]={head}")
        print(f"Started a run that asks for a Mac for {head}.", flush=True)

    # Whether the job of a run of WORKFLOW ended, by the listed runs or, for an attempt that they do not know, by a
    # request. A run of WORKFLOW has one job, and an attempt has ended when a later one exists.
    def _has_ended(self, job: tuple[int, int], runs: list[dict]) -> bool:
        number, attempt = job
        listed = (run for run in runs if run["id"] == number and run["run_attempt"] >= attempt)
        run = next(listed, None) or self._api(f"actions/runs/{number}")
        return run["run_attempt"] > attempt or run["status"] == COMPLETED

    # The request of the head with the log, with the conclusion WITHDRAWN when GitHub had no Mac for it. GitHub may call
    # such a run failed, and only the annotation of its job tells the cause. Asks for that only when the run counts as
    # failed and the head has no result, because the cause matters for no other.
    def _with_cause(self, request: MacRequest | None, log: tuple[Entry, ...]) -> MacRequest | None:
        has_result = bool(log) and log[-1].kind in RESULTS

        if request is None or not request.has_ended or request.conclusion in (SUCCESS, CANCELED) or has_result:
            return request

        jobs = self._api(f"actions/runs/{request.run}/jobs")["jobs"]
        messages = [annotation["message"] for job in jobs
            for annotation in self._api(f"check-runs/{job['id']}/annotations")]
        is_withdrawn = any(NO_MAC in message for message in messages)
        return replace(request, conclusion=WITHDRAWN) if is_withdrawn else request

    # The 40 newest open pull requests into the base branch, as GraphQL gives them.
    def _open_pull_requests(self) -> list[dict]:
        return self._graphql(ALL_OPEN, "-f", f"base={self._base}")["pullRequests"]["nodes"]

    # What GraphQL gives for the repo in the query with the further fields.
    def _graphql(self, query: str, *fields: str) -> dict:
        owner, name = self._repository.split("/")
        return self._gh("graphql", "-f", f"query={query}", "-f", f"owner={owner}", "-f", f"name={name}", "-f",
            f"check={CHECK}", "-F", f"app={ACTIONS_APP}", *fields)["data"]["repository"]

    # The pull request that GraphQL gives as the node, with the request of its head.
    def _read(self, node: dict, request: MacRequest | None) -> PullRequest:
        head = node["headRefOid"]
        commit = next((found["commit"] for found in node["commits"]["nodes"] if found["commit"]["oid"] == head), {})
        shown = (commit.get("status") or {}).get("context")
        suites = [suite for suite in commit.get("checkSuites", {}).get("nodes", []) if suite["workflowRun"]
            and suite["workflowRun"]["event"] == "pull_request" and suite["workflowRun"]["workflow"]["name"] == TESTS]
        newest = max(suites, key=lambda suite: suite["workflowRun"]["databaseId"], default=None)
        status = Status(shown["state"].lower(), shown["description"] or "", shown["targetUrl"] or "") if shown else None
        return PullRequest(node["number"], head, node["isDraft"], node["isCrossRepository"],
            newest["workflowRun"]["databaseId"] if newest else 0, _tests_state(newest), request, status)

    # The answer of the repo's REST API to the arguments of gh api: the path within the repo, before it -X and a method
    # when it is not GET, and after it the fields.
    def _api(self, *arguments: str):
        place = 2 if arguments[0] == "-X" else 0
        path = f"repos/{self._repository}/{arguments[place]}"
        return self._gh(*arguments[:place], path, *arguments[place + 1:])

    # The JSON that gh api prints for the arguments, or None when it prints nothing. Tries again after a failure of the
    # server or the connection.
    def _gh(self, *arguments: str):
        for tried in range(1, TRIES + 1):
            answer = subprocess.run(["gh", "api", *arguments], capture_output=True, text=True, timeout=REQUEST_SECONDS,
                env=self._environment())

            if answer.returncode == 0:
                return json.loads(answer.stdout) if answer.stdout.strip() else None

            if re.search(r"HTTP 4\d\d", answer.stderr) or tried == TRIES:
                raise subprocess.CalledProcessError(answer.returncode, answer.args, answer.stdout, answer.stderr)

            time.sleep(TRY_AGAIN_SECONDS)

    # The environment of gh.
    def _environment(self) -> dict[str, str]:
        return {**os.environ, "GH_TOKEN": self._token}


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
    return MacRequest(run["id"], run["status"], run["conclusion"] or "",
        datetime.fromisoformat(run["run_started_at"].replace("Z", "+00:00")).timestamp(), is_by_hand)


# The state of the Tests run whose check suite GraphQL gives, if any.
def _tests_state(suite: dict | None) -> TestsState:
    if suite is None:
        return TestsState.MISSING

    if suite["checkRuns"]["totalCount"]:
        return TestsState.RED

    if suite["status"] != "COMPLETED":
        return TestsState.RUNNING

    return {"SUCCESS": TestsState.GREEN, "CANCELLED": TestsState.CANCELED}.get(suite["conclusion"], TestsState.RED)
