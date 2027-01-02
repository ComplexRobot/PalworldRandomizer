# The cases of the test of one head: its limit, its environment and what counts as a result. They run on Linux with
# folders of their own in the place of those of the Mac.
import os
import shutil
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

import downloads
import folders
import test_head
from case_tools import runs
from checkout import Conflict
from checks import NOTES_FILE, SUMMARY_FILE, Note
from mark import Mark
from pull_request import PullRequest
from status import Status
from tests_state import TestsState

# A checkout's system_checks.py that notes the start of a step, prints its environment and starts a process that stays.
HANGING = f"""
import os, subprocess, time
from pathlib import Path
Path(os.environ["RUNNER_TEMP"], "{NOTES_FILE}").write_text("{Note.STARTED.value}\\tHanging step\\n")
print(sorted(os.environ), flush=True)
subprocess.Popen(["sleep", "987"])
time.sleep(987)
"""

# The errors of a command of git or gh that failed.
FAILURE = subprocess.CalledProcessError(128, "git")

# Pull request 1, whose head the Mac of run 5 tests.
TESTED = PullRequest(1, "head1", "main", 7, TestsState.GREEN, 0,
    Status("pending", "", "https://x/runs/5", Mark.TESTING, 0))


# A checkout's system_checks.py that writes the notes, each a note and the name of a step, and fails.
def failing(*notes: tuple[Note, str]) -> str:
    text = "".join(f"{note.value}\t{name}\n" for note, name in notes)
    return (f"import os, sys; open(os.path.join(os.environ['RUNNER_TEMP'], '{NOTES_FILE}'), 'a')"
        f".write({text!r}.replace('PART', sys.argv[2])); sys.exit(1)")


# The test of one head by test_head.py.
class HeadCases(unittest.TestCase):
    # Gives each case a checkout with a system_checks.py that passes, downloads that end at once without a file, and
    # a test with a stand-in for GitHub.
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.hub = mock.Mock(pull_requests=lambda: [TESTED])
        self.log = self.folder / "log.txt"

        for patch in (*(mock.patch.object(folders, name, self.folder / place) for name, place in (("FOLDER", "."),
            ("CHECKOUT", "checkout"), ("TEMP", "temp"), ("RESULT", "result.json"), ("REGISTRY", "registry"))),
            mock.patch.object(test_head, "copy"), mock.patch.object(test_head, "check_out"),
            mock.patch.object(downloads, "SCRIPT", self.folder / "downloads.sh")):
            patch.start()
            self.addCleanup(patch.stop)

        self.script = folders.CHECKOUT / test_head.SCRIPT
        self.script.parent.mkdir(parents=True)
        self.script.write_text("")
        downloads.SCRIPT.write_text("")

    # The mark and the description of the result. Leaves no temporary folder for the next round of a case.
    def result(self) -> tuple[Mark, str]:
        self.log.touch()

        try:
            return test_head.HeadTest(self.hub, TESTED, self.log).run()
        finally:
            shutil.rmtree(folders.TEMP, ignore_errors=True)

    # The limit ends the test and the process that it started. The test sees no token.
    def test_a_hanging_test_ends_at_its_limit_with_its_processes(self) -> None:
        self.script.write_text(HANGING)

        with (mock.patch.object(test_head, "TEST_MINUTES", 0.05),
            mock.patch.dict(os.environ, {"GH_TOKEN": "secret", "ACTIONS_RUNTIME_TOKEN": "secret"})):
            mark, description = self.result()

        self.assertEqual((Mark.FAILED, "Failed: Hanging step ran into the limit of 0.05 minutes"), (mark, description))
        self.assertFalse(runs("sleep 987"))
        log = self.log.read_text()
        self.assertIn("RUNNER_TEMP", log)
        self.assertNotIn("TOKEN", log)

    # Git fails at the checkout, which does not count as a failure of the head.
    def test_a_fault_outside_the_tests_is_no_result(self) -> None:
        test_head.check_out.side_effect = FAILURE
        self.assertIs(Mark.LOST, self.result()[0])

    # GitHub gives the Mac nothing but the pull requests. Both parts run on the checkout, one after the other, whatever
    # became of the other tests of the head.
    def test_the_test_reads_nothing_of_the_tests_run(self) -> None:
        self.script.write_text("import sys; print('part', sys.argv[2])")

        for tests in TestsState:
            with self.subTest(tests=tests), mock.patch.object(test_head, "LOOK_SECONDS", 0):
                self.hub = mock.Mock(spec=["pull_requests"], pull_requests=lambda: [replace(TESTED, tests=tests)])
                self.assertEqual((Mark.PASSED, "Passed"), self.result())
                log = self.log.read_text()
                self.assertEqual(["part desktop", "part platform"], log.splitlines()[-2:])

    # A failed step fails the head, and the part after it still runs. After a failed download the head gets no result.
    def test_a_failed_step_counts_and_a_failed_download_does_not(self) -> None:
        for notes, expected in (([(Note.FAILED, "PART")], (Mark.FAILED, "Failed: desktop, platform")),
            ([(Note.UNAVAILABLE, "Packages"), (Note.FAILED, "Driver")],
            (Mark.LOST, "PyPI did not give the packages of the tests"))):
            self.script.write_text(failing(*notes))
            self.assertEqual(expected, self.result())

    # A head that conflicts and one without system_checks.py are incomplete, and the description says why.
    def test_a_conflict_and_a_missing_script_say_so_and_are_no_failure(self) -> None:
        test_head.check_out.side_effect = Conflict
        self.assertEqual((Mark.INCOMPLETE, "Not tested: conflicts with the newest main. Merge that and push"),
            self.result())
        test_head.check_out.side_effect = None
        self.script.unlink()
        mark, description = self.result()
        self.assertIs(Mark.INCOMPLETE, mark)
        self.assertIn("system_checks.py is missing", description)

    # The log starts with the result and with what the tests wrote into their summary, if they got so far.
    def test_the_log_starts_with_the_result_and_the_summary(self) -> None:
        self.assertEqual("Checks on macOS of #1\nlost: No Mac\n\n", test_head.log_start("#1", Mark.LOST, "No Mac"))
        folders.TEMP.mkdir()
        (folders.TEMP / SUMMARY_FILE).write_text("### Real app\n\n- A retried check\n\n")
        self.assertEqual("Checks on macOS of #1\npassed: Passed\n\n### Real app\n\n- A retried check\n\n",
            test_head.log_start("#1", Mark.PASSED, "Passed"))

    # The status of the head was written anew during the test, which ends without a result.
    def test_a_test_ends_when_the_head_was_taken_back(self) -> None:
        self.script.write_text("import time; time.sleep(60)")
        self.hub.pull_requests = lambda: [replace(TESTED, status=replace(TESTED.status, written=9))]

        with mock.patch.object(test_head, "LOOK_SECONDS", 0):
            self.assertIs(Mark.LOST, self.result()[0])


if __name__ == "__main__":
    unittest.main()