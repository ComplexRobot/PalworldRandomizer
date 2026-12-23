# The cases of how github_hub.py reads the answers of GitHub. The answers have the form that GitHub gave in trials.
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import github_hub
from entry import Entry
from github_hub import GitHubHub
from kind import Kind
from mac_request import CANCELED, COMPLETED, WITHDRAWN, MacRequest
from tests_state import TestsState

HEAD = "a" * 40
NO_MAC = "The job was not acquired by Runner of type hosted even after multiple attempts"
BY_WORKFLOW = "The run was canceled by @github-actions[bot]."
BY_PERSON = "The run was canceled by @someone."


# A run of the workflow as GitHub lists it.
def run(number: int, status: str = COMPLETED, attempt: int = 1, **fields: object) -> dict:
    return {"id": number, "status": status, "run_attempt": attempt, "conclusion": None, "event": "workflow_run",
        "display_title": f"Mac tests asked for by {HEAD}", "run_started_at": "2026-12-23T16:48:05Z",
        "triggering_actor": {"login": "someone"}, **fields}


class RequestCases(unittest.TestCase):
    # The conclusion of an ended request with GitHub's conclusion of the run and the annotation of its job, for a head
    # with the log.
    def conclusion(self, concluded: str, annotation: str, log: tuple[Entry, ...] = ()) -> str:
        answers = {"actions/runs/1/jobs": {"jobs": [{"id": 2}]}, "check-runs/2/annotations": [{"message": annotation}]}

        with TemporaryDirectory() as folder, mock.patch.object(GitHubHub, "_api", lambda _, path: answers[path]):
            hub = GitHubHub("owner/repo", "main", Path(folder, "repo.git"), "")
            return hub._with_cause(MacRequest(1, COMPLETED, concluded), log).conclusion

    def test_a_request_without_a_mac_is_withdrawn_whatever_github_calls_its_run(self) -> None:
        for concluded in ("failure", CANCELED):
            self.assertEqual(WITHDRAWN, self.conclusion(concluded, NO_MAC))

    def test_a_request_that_a_workflow_canceled_is_withdrawn(self) -> None:
        self.assertEqual(WITHDRAWN, self.conclusion(CANCELED, BY_WORKFLOW))

    def test_a_request_that_a_person_canceled_or_that_failed_keeps_its_conclusion(self) -> None:
        self.assertEqual(CANCELED, self.conclusion(CANCELED, BY_PERSON))
        self.assertEqual("failure", self.conclusion("failure", "Process completed with exit code 1."))

    def test_the_newest_request_counts_and_a_skipped_one_does_not(self) -> None:
        runs = [run(3, conclusion="skipped"), run(2, "queued"), run(1)]
        self.assertEqual(2, github_hub._requests(runs)[HEAD].run)

    def test_only_a_person_asks_by_hand(self) -> None:
        bot = {"login": "github-actions[bot]"}
        self.assertFalse(github_hub._request(run(1)).is_by_hand)
        self.assertTrue(github_hub._request(run(1, attempt=2)).is_by_hand)
        self.assertTrue(github_hub._request(run(1, event="workflow_dispatch")).is_by_hand)
        self.assertFalse(github_hub._request(run(1, attempt=2, triggering_actor=bot)).is_by_hand)

    def test_a_job_has_ended_with_its_run_or_when_a_later_attempt_exists(self) -> None:
        with TemporaryDirectory() as folder:
            hub = GitHubHub("owner/repo", "main", Path(folder, "repo.git"), "")
            self.assertTrue(hub._has_ended((1, 1), [run(1)]))
            self.assertTrue(hub._has_ended((1, 1), [run(1, "in_progress", 2)]))
            self.assertFalse(hub._has_ended((1, 2), [run(1, "in_progress", 2)]))

            with mock.patch.object(hub, "_api", return_value=run(1, "in_progress", 2)):
                self.assertFalse(hub._has_ended((1, 2), [run(1)]))


class StateCases(unittest.TestCase):
    def test_the_state_of_the_other_tests(self) -> None:
        for expected, status, conclusion, failed in ((TestsState.RUNNING, "IN_PROGRESS", None, 0),
            (TestsState.RED, "IN_PROGRESS", None, 1), (TestsState.GREEN, "COMPLETED", "SUCCESS", 0),
            (TestsState.CANCELED, "COMPLETED", "CANCELLED", 0), (TestsState.RED, "COMPLETED", "FAILURE", 1),
            (TestsState.RED, "COMPLETED", "STARTUP_FAILURE", 0)):
            suite = {"status": status, "conclusion": conclusion, "checkRuns": {"totalCount": failed}}
            self.assertIs(expected, github_hub._tests_state(suite))

        self.assertIs(TestsState.RUNNING, github_hub._tests_state(None))


if __name__ == "__main__":
    unittest.main()
