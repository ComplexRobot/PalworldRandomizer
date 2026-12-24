# The cases of how the scripts read the answers of GitHub and the result of a Mac. The answers have the form that GitHub
# gave in trials.
import subprocess
import unittest
from unittest import mock

import commands
import github_hub
from github_hub import GitHubHub
from mac_run import COMPLETED, MacRun
from mark import Mark
from result import MOST_CHARACTERS, read_result, write_result
from status import Status
from tests_state import TestsState

HEAD = "a" * 40
MOMENT = "2026-12-23T16:48:05Z"


# A pull request as GraphQL gives it, whose Tests run goes on.
def node(number: int, head: str = HEAD, is_fork: bool = False, base: str = "main") -> dict:
    suite = {"status": "IN_PROGRESS", "conclusion": None, "checkRuns": {"totalCount": 0}, "workflowRun": {
        "databaseId": 7, "event": "pull_request", "updatedAt": MOMENT, "workflow": {"name": "Tests"}}}
    shown = {"state": "PENDING", "description": "In test on a Mac", "targetUrl": "https://x/runs/8#testing",
        "createdAt": MOMENT}
    commit = {"status": {"context": shown}, "checkSuites": {"nodes": [suite]}}
    return {"number": number, "isCrossRepository": is_fork, "baseRefName": base, "headRefOid": head,
        "commits": {"nodes": [{"commit": commit}]}}


# A run that asks for a Mac as GitHub lists it, with the other fields.
def mac_run(**fields: object) -> dict:
    return {"id": 1, "display_title": f"Mac tests asked for by {HEAD}", "status": COMPLETED, "run_started_at": MOMENT,
        "event": "workflow_run", "run_attempt": 1, **fields}


# What GitHubHub reads from GitHub and asks of it.
class HubCases(unittest.TestCase):
    # Gives each case a hub.
    def setUp(self) -> None:
        self.hub = GitHubHub("owner/repo")

    # A pull request may go into any branch. One from a fork is left out, and so is one of two with the same head.
    def test_pull_requests_into_every_branch_count_and_forks_do_not(self) -> None:
        nodes = [node(4), node(3, base="agent/other"), node(2, "b" * 40, is_fork=True)]

        with mock.patch.object(github_hub, "_gh", return_value={"data": {"repository": {"pullRequests": {
            "nodes": nodes}}}}):
            found = self.hub.pull_requests()

        self.assertEqual([(3, "agent/other")], [(each.number, each.base) for each in found])
        self.assertTrue(found[0].is_tested_by(8))
        self.assertEqual(f"3-aaaaaaaa-{github_hub._seconds(MOMENT):.0f}", found[0].test_name)

    # GitHub refuses to run a request again, so a new one takes its place.
    def test_a_request_that_github_refuses_to_run_again_is_replaced(self) -> None:
        for refused, count in ((False, 1), (True, 2)):
            refusal = subprocess.CalledProcessError(1, "gh", "", "This workflow run cannot be retried (HTTP 403)")

            # Refuses to run a request again when the case says so, and answers everything else.
            def answer(*arguments: str) -> dict:
                if refused and arguments[-1].endswith("/rerun"):
                    raise refusal

                return {"default_branch": "main"}

            with mock.patch.object(self.hub, "_api", side_effect=answer) as api:
                self.hub.ask(HEAD, MacRun(5, HEAD, COMPLETED, 0))

            posts = [call.args for call in api.call_args_list if call.args[0] == "-X"]
            self.assertEqual(count, len(posts))
            self.assertEqual(refused, posts[-1][-1] == f"inputs[head]={HEAD}")

    # Only a run that somebody started by hand or that ran again counts as asked for.
    def test_only_a_person_or_the_coordinator_asks_again(self) -> None:
        for event, attempt, expected in (("workflow_run", 1, False), ("workflow_run", 2, True),
            ("workflow_dispatch", 1, True)):
            run = github_hub.read_run(mac_run(event=event, run_attempt=attempt))
            self.assertEqual((HEAD, expected), (run.head, run.is_asked_for))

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
            suite = {"status": status, "conclusion": conclusion, "checkRuns": {"totalCount": failed}}
            self.assertIs(expected, github_hub.tests_state(suite))

        self.assertIs(TestsState.MISSING, github_hub.tests_state(None))


# The text in which a Mac hands over a result.
class ResultCases(unittest.TestCase):
    # The text loses its line breaks and is cut to MOST_CHARACTERS.
    def test_a_result_is_read_as_one_short_line(self) -> None:
        text = write_result(Mark.FAILED, "a\n::error::b" + "c" * 500, True)
        status, is_last = read_result(text, "https://log")
        self.assertEqual(("failure", Mark.FAILED, "https://log", True), (status.state, status.mark, status.address,
            is_last))
        self.assertTrue(status.description.startswith("a::error::b"))
        self.assertEqual(MOST_CHARACTERS, len(status.description))

    # Text in any other form counts as a lost result.
    def test_any_other_text_is_no_result(self) -> None:
        for text in ("", "[]", "{}", '"passed"', '{"mark": "testing", "description": ""}', '{"mark": ["passed"]}',
            "{" * 5000):
            self.assertIs(Mark.LOST, read_result(text, "")[0].mark)


# The new tries after a command failed.
class CommandCases(unittest.TestCase):
    # Runs a command that fails with each of the texts in turn and then prints done, and returns what that printed and
    # the number of the tries.
    def tries(self, *failures: str) -> tuple[str, int]:
        answers = [subprocess.CalledProcessError(1, "gh", "", text) for text in failures]

        with (mock.patch.object(commands, "_run_once", side_effect=[*answers, "done"]) as run_once,
            mock.patch.object(commands.time, "sleep")):
            try:
                return commands.run(["gh"], 1, github_hub.is_refusal), run_once.call_count
            except subprocess.CalledProcessError:
                return "refused", run_once.call_count

    # A fault of the network and a rate limit get another try, and a refusal gets none.
    def test_faults_and_rate_limits_are_tried_again_and_refusals_are_not(self) -> None:
        self.assertEqual(("done", 3), self.tries("error connecting to api.github.com", "HTTP 502"))
        self.assertEqual(("done", 2), self.tries("API rate limit exceeded (HTTP 403)"))
        self.assertEqual(("refused", 1), self.tries("Validation Failed (HTTP 422)"))


if __name__ == "__main__":
    unittest.main()