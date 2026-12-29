# The cases of how the scripts read the answers of GitHub and what they ask of it. Their gh is a stand-in, whose answers
# have the form that GitHub gave in trials.
import json
import subprocess
import unittest
from collections.abc import Callable
from unittest import mock

import commands
import github_hub
import share_macs
from coordinator import Coordinator
from github_hub import GitHubHub, read_time
from mac_run import COMPLETED, IN_PROGRESS, MacRun
from mark import Mark
from status import Status
from tests_state import TestsState

HEAD = "a" * 40
MOMENT = "2026-12-23T16:48:05Z"
REFUSAL = subprocess.CalledProcessError(1, "gh", "", "This workflow run cannot be retried (HTTP 403)")


# A check suite of a Tests run that goes on, as GraphQL gives it, which a fork or a push to this repo caused.
def suite(run: int = 7, is_fork: bool = False, **fields: object) -> dict:
    return {"status": "IN_PROGRESS", "conclusion": None, "checkRuns": {"totalCount": 0},
        "push": None if is_fork else {"nextSha": HEAD}, "workflowRun": {"databaseId": run, "event": "pull_request",
        "updatedAt": MOMENT, "workflow": {"name": "Tests"}}, **fields}


# A pull request as GraphQL gives it, which a Mac tests.
def node(number: int, *suites: dict, base: str = "main") -> dict:
    shown = {"state": "PENDING", "description": "In test on a Mac", "targetUrl": "https://x/runs/8#testing",
        "createdAt": MOMENT}
    commit = {"status": {"context": shown}, "checkSuites": {"nodes": suites or [suite()]}}
    return {"number": number, "isCrossRepository": False, "baseRefName": base, "headRefOid": HEAD,
        "commits": {"nodes": [{"commit": commit}]}}


# A run that asks for a Mac as GitHub lists it, with the other fields.
def mac_run(**fields: object) -> dict:
    return {"id": 1, "display_title": f"Mac tests asked for by {HEAD}", "status": COMPLETED, "run_started_at": MOMENT,
        "event": "workflow_run", "head_branch": "main", "conclusion": None, "run_attempt": 1, **fields}


# What GitHubHub reads from GitHub and asks of it.
class HubCases(unittest.TestCase):
    # Gives each case a hub, whose commands go to the list sent and get the answer of the case.
    def setUp(self) -> None:
        self.hub = GitHubHub("owner/repo")
        self.sent: list[list[str]] = []
        self.answer: Callable[[list[str]], object] = lambda _: None
        patch = mock.patch.object(commands, "run", side_effect=self.run_command)
        patch.start()
        self.addCleanup(patch.stop)

    # Keeps the command and prints the answer as gh does.
    def run_command(self, command: list[str], *_: object) -> str:
        self.sent.append(command)
        return json.dumps(self.answer(command))

    # Lets GitHub give the branches of the repo on pages, each branch with the IDs of its pull requests, and the nodes
    # as the pull requests.
    def answer_pages(self, pages: list[list[list[str]]], nodes: list[dict]) -> None:
        listed = [{"data": {"repository": {"refs": {"nodes": [{"associatedPullRequests": {"nodes": [{"id": each}
            for each in branch]}} for branch in page]}}}} for page in pages]
        self.answer = lambda command: listed if "--paginate" in command else {"data": {"nodes": nodes}}

    # GitHub is asked for the pull requests of each branch of this repo, on every page. A pull request may go into any
    # branch, and of two with the same head the older one counts.
    def test_the_pull_requests_of_every_branch_count(self) -> None:
        self.answer_pages([[[], ["four"]], [["three"]]], [node(4), node(3, base="agent/other")])
        pull_requests = self.hub.pull_requests()
        self.assertEqual([(3, "agent/other")], [(each.number, each.base) for each in pull_requests])
        self.assertTrue(pull_requests[0].is_tested_by(8))
        self.assertEqual(f"3-aaaaaaaa-{read_time(MOMENT):.0f}", pull_requests[0].test_name)
        self.assertEqual(["ids[]=four", "ids[]=three"],
            [argument for argument in self.sent[-1] if argument.startswith("ids[]=")])

    # A fork uses a commit of this repo for a pull request of its own, whose later Tests run waits for an approval. The
    # state of the head follows from its own run, and without one the tests are missing.
    def test_the_tests_run_of_a_fork_at_the_same_commit_does_not_count(self) -> None:
        foreign = suite(9, is_fork=True, status="COMPLETED", conclusion="ACTION_REQUIRED")

        for suites, expected in (((suite(), foreign), (7, TestsState.RUNNING)), ((foreign,), (0, TestsState.MISSING))):
            self.answer_pages([[["one"]]], [node(1, *suites)])
            pull_request = self.hub.pull_requests()[0]
            self.assertEqual(expected, (pull_request.tests_run, pull_request.tests))

    # A run of a fork, a push to a trial branch, a start by hand on one and a skipped run stand in GitHub's list under
    # the same file, and none of them asks for a Mac or has one.
    def test_only_a_run_from_the_default_branch_counts_as_a_mac(self) -> None:
        runs = [mac_run(id=number, event=event, status=IN_PROGRESS) for number, event in enumerate(("pull_request",
            "push", "pull_request_target", "schedule", "workflow_run", "workflow_dispatch"))]
        runs += [mac_run(id=6, event="workflow_dispatch", head_branch="trial/mac"), mac_run(id=7, conclusion="skipped")]
        self.answer = lambda _: {"workflow_runs": runs, "default_branch": "main"}
        self.assertEqual([4, 5], [run.id for run in self.hub.runs()])

    # A request that was canceled before it got a Mac has a job without a runner.
    def test_a_run_has_a_machine_once_its_job_has_a_runner(self) -> None:
        for runner, expected in ((0, False), (None, False), (21, True)):
            self.answer = lambda _: {"jobs": [{"runner_id": runner}]}
            self.assertEqual(expected, self.hub.has_machine(1))

    # GitHub refuses to run a request again, so a new one takes its place.
    def test_a_request_that_github_refuses_to_run_again_is_replaced(self) -> None:
        for is_refused, count in ((False, 1), (True, 2)):
            self.sent.clear()

            # Refuses to run a request again when the case says so, and answers everything else.
            def answer(command: list[str]) -> dict:
                if is_refused and command[-1].endswith("/rerun"):
                    raise REFUSAL

                return {"default_branch": "main"}

            self.answer = answer
            self.hub.ask(HEAD, MacRun(5, HEAD, COMPLETED, 0))
            posts = [command for command in self.sent if "POST" in command]
            self.assertEqual(count, len(posts))
            self.assertEqual(is_refused, posts[-1][-1] == f"inputs[head]={HEAD}")

    # The coordinator is at its limit with work left, and GitHub refuses to start the next one. The script fails, which
    # turns its run red.
    def test_a_refused_start_of_the_next_coordinator_is_an_error(self) -> None:
        # Refuses each start.
        def answer(command: list[str]) -> dict:
            if "POST" in command:
                raise REFUSAL

            return {"default_branch": "main"}

        self.answer = answer

        with (mock.patch.object(Coordinator, "work", return_value=True),
            mock.patch.dict("os.environ", {"GITHUB_REPOSITORY": "owner/repo", "GITHUB_RUN_ID": "9"}),
            self.assertRaises(subprocess.CalledProcessError)):
            share_macs.main()

        self.assertIn("repos/owner/repo/actions/workflows/share-macs.yml/dispatches", self.sent[-1])

    # Only a run that a person or the coordinator started or repeated counts as asked for.
    def test_only_a_person_or_the_coordinator_asks_again(self) -> None:
        for event, attempt, expected in (("workflow_run", 1, False), ("workflow_run", 2, True),
            ("workflow_dispatch", 1, True)):
            run = github_hub.read_run(mac_run(event=event, run_attempt=attempt))
            self.assertEqual((HEAD, expected), (run.head, run.is_asked_for))

    # A Mac asks GitHub for its own run alone.
    def test_a_mac_reads_its_own_run(self) -> None:
        self.answer = lambda _: mac_run(id=5, event="workflow_dispatch")
        self.assertEqual(MacRun(5, HEAD, COMPLETED, read_time(MOMENT), True), self.hub.run(5))
        self.assertEqual("repos/owner/repo/actions/runs/5", self.sent[-1][-1])

    # A status that is read back has the same mark and run.
    def test_a_status_keeps_its_mark(self) -> None:
        for mark in Mark:
            status = Status("pending", "text", "https://x/runs/8/artifacts/9", mark)
            self.assertEqual(status, Status.read("pending", "text", status.url, 0))
            self.assertEqual(8, status.run)

    # The state of the Tests run follows from its status, its conclusion and its failed jobs.
    def test_the_state_of_the_other_tests(self) -> None:
        for expected, status, conclusion, failed in ((TestsState.RUNNING, "IN_PROGRESS", None, 0),
            (TestsState.RED, "IN_PROGRESS", None, 1), (TestsState.GREEN, "COMPLETED", "SUCCESS", 0),
            (TestsState.CANCELED, "COMPLETED", "CANCELLED", 0), (TestsState.RED, "COMPLETED", "FAILURE", 1),
            (TestsState.RED, "COMPLETED", "STARTUP_FAILURE", 0)):
            self.assertIs(expected, github_hub.tests_state(suite(status=status, conclusion=conclusion,
                checkRuns={"totalCount": failed})))

        self.assertIs(TestsState.MISSING, github_hub.tests_state(None))


if __name__ == "__main__":
    unittest.main()