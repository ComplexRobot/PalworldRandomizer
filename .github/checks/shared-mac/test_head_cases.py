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

import folders
import test_head
from case_tools import commit_all, runs
from checkout import Conflict
from checks import CHECKS_FOLDER, NOTES_FILE, TEST_GROUPS, Note
from git import git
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

# The document in the checkout, which no Mac uses.
DOCUMENT = "README.md"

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
    # Gives each case a checkout with a system_checks.py that passes, and a test with a stand-in for GitHub.
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.hub = mock.Mock(pull_requests=lambda: [TESTED])
        self.log = self.folder / "log.txt"

        for patch in (*(mock.patch.object(folders, name, self.folder / place) for name, place in (("FOLDER", "."),
            ("CHECKOUT", "checkout"), ("TEMP", "temp"), ("RESULT", "result.json"))),
            mock.patch.object(test_head, "copy"), mock.patch.object(test_head, "check_out")):
            patch.start()
            self.addCleanup(patch.stop)

        self.script = folders.CHECKOUT / test_head.SCRIPT
        self.script.parent.mkdir(parents=True)
        self.script.write_text("")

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

    # Commits a checkout with a document, the list and the real test_groups.py, to which the pull request added the
    # code. The tests print the names of the files and folders that they find.
    def commit_checkout(self, test_groups: str, added: str = "") -> None:
        for module in CHECKS_FOLDER.glob("*.py"):
            shutil.copy(module, self.script.parent)

        script = folders.CHECKOUT / test_head.REMOVAL_SCRIPT
        script.write_text(script.read_text().replace("\nif __name__ ==", f"\n{added}\n\nif __name__ =="))
        (folders.CHECKOUT / TEST_GROUPS).write_text(test_groups)
        (folders.CHECKOUT / DOCUMENT).touch()
        self.script.write_text("import os; print(sorted(os.listdir()))")
        git(folders.CHECKOUT, "init", "--quiet")
        commit_all(folders.CHECKOUT)

    # Both parts run without the file that no Mac uses by the list, also when the pull request adds a group of tests
    # that the default branch does not know. The script that removes the file sees no token.
    def test_a_file_that_no_mac_uses_is_gone(self) -> None:
        for groups, added in (("mac", ""), ("mac new", 'TESTS["new"] = "New tests"\nprint(sorted(os.environ))')):
            with self.subTest(groups=groups), mock.patch.dict(os.environ, {"GH_TOKEN": "secret"}):
                self.commit_checkout(f"/.github/** {groups}\n/{DOCUMENT}\n", added)
                self.assertEqual((Mark.PASSED, "Passed"), self.result())
                log = self.log.read_text()
                self.assertEqual(["['.git', '.github']"] * 2, log.splitlines()[-2:])
                self.assertNotIn("TOKEN", log)

    # The list of the pull request cannot be read. The head fails without its tests, and the description names the
    # script, whose output in the log says why.
    def test_a_removal_that_fails_fails_the_head(self) -> None:
        self.commit_checkout(f"/{DOCUMENT} unknown\n")
        self.assertEqual((Mark.FAILED, "Failed: .github/checks/test_groups.py remove mac ended with exit code 1"),
            self.result())
        log = self.log.read_text()
        self.assertIn(f"{TEST_GROUPS} cannot be read: Line 1, /{DOCUMENT} unknown, ", log)
        self.assertNotIn(f"{DOCUMENT}'", log)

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

    # The status of the head was written anew during the test, which ends without a result.
    def test_a_test_ends_when_the_head_was_taken_back(self) -> None:
        self.script.write_text("import time; time.sleep(60)")
        self.hub.pull_requests = lambda: [replace(TESTED, status=replace(TESTED.status, written=9))]

        with mock.patch.object(test_head, "LOOK_SECONDS", 0):
            self.assertIs(Mark.LOST, self.result()[0])


if __name__ == "__main__":
    unittest.main()