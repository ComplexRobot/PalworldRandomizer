# The cases of how the scripts read the answers of GitHub and the result of a Mac. The answers have the form that GitHub
# gave in trials.
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import commands
import github_hub
from entry import Entry
from github_hub import GitHubHub
from kind import Kind
from mac_request import CANCELED, COMPLETED, WITHDRAWN, MacRequest
from result import MOST_CHARACTERS, read_result
from task import Task
from tests_state import TestsState

HEAD = "a" * 40
OTHER_HEAD = "b" * 40
NO_MAC = "The job was not acquired by Runner of type hosted even after multiple attempts"
MOMENT = "2026-12-23T16:48:05Z"


# A run of the workflow as GitHub lists it.
def run(number: int, status: str = COMPLETED, attempt: int = 1, **fields: object) -> dict:
    return {"id": number, "status": status, "run_attempt": attempt, "conclusion": None, "event": "workflow_run",
        "display_title": f"Mac tests asked for by {HEAD}", "run_started_at": MOMENT,
        "triggering_actor": {"login": "someone"}, **fields}


# A pull request as GraphQL gives it, whose Tests run goes on.
def node(number: int, head: str, base: str = "main", **fields: object) -> dict:
    suite = {"status": "IN_PROGRESS", "conclusion": None, "checkRuns": {"totalCount": 0}, "workflowRun": {
        "databaseId": 7, "event": "pull_request", "updatedAt": MOMENT, "workflow": {"name": "Tests"}}}
    commit = {"oid": head, "status": None, "checkSuites": {"nodes": [suite]}}
    return {"number": number, "state": "OPEN", "isDraft": False, "isCrossRepository": False, "baseRefName": base,
        "headRefOid": head, "commits": {"nodes": [{"commit": commit}]}, **fields}


class HubCases(unittest.TestCase):
    # Gives each case a hub with a folder of its own.
    def setUp(self) -> None:
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.hub = GitHubHub("owner/repo", Path(folder.name, "repo.git"))

    # The conclusion of an ended request with GitHub's conclusion of the run and the annotation of its job, for a head
    # with the log.
    def conclusion(self, concluded: str, annotation: str, log: tuple[Entry, ...] = ()) -> str:
        answers = {"actions/runs/1/jobs": {"jobs": [{"id": 2}]}, "check-runs/2/annotations": [{"message": annotation}]}

        with mock.patch.object(self.hub, "_api", lambda path: answers[path]):
            return self.hub._with_cause(MacRequest(1, COMPLETED, concluded), log).conclusion

    def test_a_failed_request_is_withdrawn_only_when_github_had_no_mac(self) -> None:
        self.assertEqual(WITHDRAWN, self.conclusion("failure", NO_MAC))
        self.assertEqual("failure", self.conclusion("failure", "Process completed with exit code 1."))

    def test_a_canceled_request_keeps_its_conclusion(self) -> None:
        self.assertEqual(CANCELED, self.conclusion(CANCELED, "The run was canceled by @someone."))

    def test_the_newest_request_counts_and_a_skipped_one_does_not(self) -> None:
        runs = [run(3, conclusion="skipped"), run(2, "queued"), run(1)]
        self.assertEqual(2, github_hub._requests(runs)[HEAD].run)

    def test_only_a_person_asks_by_hand(self) -> None:
        bot = {"login": "github-actions[bot]"}
        self.assertFalse(github_hub._request(run(1)).is_by_hand)
        self.assertTrue(github_hub._request(run(1, attempt=2)).is_by_hand)
        self.assertTrue(github_hub._request(run(1, event="workflow_dispatch")).is_by_hand)
        self.assertFalse(github_hub._request(run(1, attempt=2, triggering_actor=bot)).is_by_hand)

    # The snapshot of the pull requests, with the runs of the workflow.
    def snapshot(self, nodes: list[dict], runs: list[dict]):
        logs = mock.Mock(read=lambda: {}, branch_heads=lambda: {HEAD, OTHER_HEAD}, below=lambda *_: [])

        with (mock.patch.object(self.hub, "_api", return_value={"workflow_runs": runs}),
            mock.patch.object(github_hub, "_gh", return_value={"data": {"repository": {"pullRequests": {
                "nodes": nodes}}}}) as query, mock.patch.object(self.hub, "_logs", logs)):
            found = self.hub.snapshot()

        self.assertNotIn("baseRefName:", " ".join(query.call_args.args))
        return found

    def test_pull_requests_into_every_branch_are_tested(self) -> None:
        found = self.snapshot([node(1, HEAD), node(2, OTHER_HEAD, "agent/other")], [])
        self.assertEqual({"main", "agent/other"}, {waits.base for waits in found.waiting((1, 1))})

    def test_a_job_goes_on_until_its_run_ends_or_starts_anew(self) -> None:
        found = self.snapshot([], [run(1), run(2, "in_progress", 2), run(3, "queued")])
        self.assertEqual({(2, 2), (3, 1)}, found.live_jobs)
        self.assertEqual({3}, found.waiting_runs)

    def test_an_old_run_that_works_is_found(self) -> None:
        taken = Entry(Kind.TAKEN, 5, 2, 0)
        old = {number: run(number, "in_progress", 2) for number in (5, 6)}
        asked = []

        def answer(path: str) -> dict:
            asked.append(path)
            return {"workflow_runs": [run(900)]} if "?" in path else old[int(path.rsplit("/", 1)[1])]

        logs = mock.Mock(read=lambda: {OTHER_HEAD: (taken,)}, branch_heads=lambda: {OTHER_HEAD}, below=lambda *_: [])
        self.hub._served_run = 6

        with (mock.patch.object(self.hub, "_api", answer), mock.patch.object(self.hub, "_logs", logs),
            mock.patch.object(self.hub, "_graphql",
                return_value={"repository": {"pullRequests": {"nodes": [node(1, OTHER_HEAD)]}}})):
            found = self.hub.snapshot()

        self.assertEqual({(5, 2), (6, 2)}, found.live_jobs)
        self.assertTrue(found.is_in_test(OTHER_HEAD))
        self.assertEqual(3, len(asked))

    def test_further_pages_of_runs_are_read_until_one_is_not_full(self) -> None:
        pages = {1: [run(9)] * github_hub.PAGE_RUNS, 2: [run(8)]}
        self.hub._pages = 10

        with mock.patch.object(self.hub, "_api", lambda path: {"workflow_runs": pages[int(path.rsplit("=", 1)[1])]}):
            self.assertEqual(github_hub.PAGE_RUNS + 1, len(self.hub._newest_runs()))

    def test_of_pull_requests_with_one_head_the_tested_one_counts(self) -> None:
        nodes = [node(1, HEAD, isCrossRepository=True), node(2, HEAD, isDraft=True), node(3, HEAD), node(4, HEAD)]
        self.assertEqual([3], [found.number for found in self.snapshot(nodes, []).pull_requests])

    def test_only_a_result_uploaded_after_the_head_was_handed_over_counts(self) -> None:
        moment = github_hub._seconds(MOMENT)
        artifact = {"id": 5, "expired": False, "created_at": MOMENT}

        for since, expired, expected in ((moment - 1, False, 5), (moment + 1, False, None), (0, True, None)):
            with mock.patch.object(self.hub, "_api", return_value={"artifacts": [{**artifact, "expired": expired}]}):
                self.assertEqual(expected, self.hub.artifact(1, "name", since))

    def test_the_result_comes_from_the_run_that_got_the_head(self) -> None:
        asked = []
        task = Task(HEAD, 1, Entry(Kind.TAKEN, 8, 1, 0, number=3))

        with mock.patch.object(self.hub, "_api", lambda path: asked.append(path) or {"artifacts": []}):
            self.assertIsNone(self.hub.result(task))

        self.assertEqual([f"actions/runs/8/artifacts?name={task.result_name}"], asked)


class ResultCases(unittest.TestCase):
    def test_a_result_is_read(self) -> None:
        text = json.dumps({"kind": "passed", "description": "Passed after 9 min"})
        self.assertEqual(Entry(Kind.PASSED, 0, 0, 0, "Passed after 9 min", "https://log"),
            read_result(text, "https://log"))

    def test_any_other_text_is_a_fault(self) -> None:
        for text in ("", "[]", "{}", '"passed"', '{"kind": "taken"}', '{"kind": ["passed"]}', "{" * 5000):
            self.assertIs(Kind.FAULT, read_result(text, "").kind)

    def test_a_description_is_one_short_line(self) -> None:
        text = json.dumps({"kind": "failed", "description": "a\n::error::b" + "c" * 500})
        found = read_result(text, "").description
        self.assertTrue(found.startswith("a::error::b"))
        self.assertEqual(MOST_CHARACTERS, len(found))


class CommandCases(unittest.TestCase):
    # Runs a command that fails with each of the texts in turn and then prints done, and returns what that printed and
    # the number of the tries.
    def tries(self, *failures: str) -> tuple[str, int]:
        answers = [subprocess.CalledProcessError(1, "gh", "", text) for text in failures]

        with (mock.patch.object(commands, "_run_once", side_effect=[*answers, "done"]) as run_once,
            mock.patch.object(commands.time, "sleep")):
            try:
                return commands.run(["gh"], 1, github_hub._is_refusal), run_once.call_count
            except subprocess.CalledProcessError:
                return "refused", run_once.call_count

    def test_faults_and_rate_limits_are_tried_again_and_refusals_are_not(self) -> None:
        self.assertEqual(("done", 2), self.tries("error connecting to api.github.com"))
        self.assertEqual(("done", 3), self.tries("HTTP 502", "API rate limit exceeded (HTTP 403)"))
        self.assertEqual(("done", 2), self.tries("You have exceeded a secondary rate limit (HTTP 429)"))
        self.assertEqual(("refused", 1), self.tries("Reference already exists (HTTP 422)"))

    def test_a_command_that_hangs_ends(self) -> None:
        with mock.patch.object(commands, "PAUSES", (0,)), self.assertRaises(subprocess.TimeoutExpired):
            commands.run(["sleep", "60"], 0.1)


class StateCases(unittest.TestCase):
    def test_the_state_of_the_other_tests(self) -> None:
        for expected, status, conclusion, failed in ((TestsState.RUNNING, "IN_PROGRESS", None, 0),
            (TestsState.RED, "IN_PROGRESS", None, 1), (TestsState.GREEN, "COMPLETED", "SUCCESS", 0),
            (TestsState.CANCELED, "COMPLETED", "CANCELLED", 0), (TestsState.RED, "COMPLETED", "FAILURE", 1),
            (TestsState.RED, "COMPLETED", "STARTUP_FAILURE", 0)):
            suite = {"status": status, "conclusion": conclusion, "checkRuns": {"totalCount": failed}}
            self.assertIs(expected, github_hub._tests_state(suite))

        self.assertIs(TestsState.MISSING, github_hub._tests_state(None))


if __name__ == "__main__":
    unittest.main()