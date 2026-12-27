# The cases of the test of one head: its limit, its environment, the wait for the browser publication and what counts as
# a result. They run on Linux with folders of their own in the place of those of the Mac.
import contextlib
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from unittest import mock

import folders
import publication
import test_head
from artifacts import PUBLICATION
from case_tools import runs
from checkout import Conflict
from checks import NOTES_FILE, Note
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
    # Gives each case a checkout with a system_checks.py that passes, and a test with a stand-in for GitHub. The
    # Tests run goes on and has a publication.
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.hub = mock.Mock(pull_requests=lambda: [TESTED])
        self.hub.has_ended.return_value = False
        self.script = self.folder / "checkout" / test_head.SCRIPT
        self.script.parent.mkdir(parents=True)
        self.script.write_text("")

        for patch in (*(mock.patch.object(folders, name, self.folder / place) for name, place in (("FOLDER", "."),
            ("CHECKOUT", "checkout"), ("TEMP", "temp"), ("RESULT", "result.json"))),
            mock.patch.object(test_head, "copy"), mock.patch.object(test_head, "check_out"),
            mock.patch.object(publication, "RETRY_SECONDS", 0)):
            patch.start()
            self.addCleanup(patch.stop)

    # The mark and the description of the result. Leaves no temporary folder for the next round of a case.
    def result(self) -> tuple[Mark, str]:
        log = self.folder / "log.txt"
        log.touch()

        try:
            return test_head.HeadTest(self.hub, TESTED, log).run()
        finally:
            shutil.rmtree(folders.TEMP, ignore_errors=True)

    # Lets the clock of the test run ahead by the seconds that the case adds to the list.
    @contextlib.contextmanager
    def clock(self) -> Iterator[list[float]]:
        real = time.monotonic
        ahead: list[float] = []

        with mock.patch.object(time, "monotonic", side_effect=lambda: real() + sum(ahead)):
            yield ahead

    # The limit ends the test and the process that it started. The test sees no token.
    def test_a_hanging_test_ends_at_its_limit_with_its_processes(self) -> None:
        self.script.write_text(HANGING)

        with (mock.patch.object(test_head, "TEST_MINUTES", 0.05),
            mock.patch.dict(os.environ, {"GH_TOKEN": "secret", "ACTIONS_RUNTIME_TOKEN": "secret"})):
            mark, description = self.result()

        self.assertEqual((Mark.FAILED, "Failed: Hanging step ran into the limit of 0.05 minutes"), (mark, description))
        self.assertFalse(runs("sleep 987"))
        log = (self.folder / "log.txt").read_text()
        self.assertIn("RUNNER_TEMP", log)
        self.assertNotIn("TOKEN", log)

    # The Tests run ends without a publication, so the head is incomplete and nothing is downloaded.
    def test_the_wait_for_the_browser_publication_ends_with_the_tests_run(self) -> None:
        self.hub.artifact.return_value = None
        self.hub.has_ended.side_effect = [False, False, True]
        mark, description = self.result()
        self.assertIs(Mark.INCOMPLETE, mark)
        self.assertIn(PUBLICATION, description)
        self.hub.download.assert_not_called()

    # The tests before the publication take 40 of the 45 minutes, and those after it a second. The head passes when the
    # publication comes or its download ends after 19 minutes, and gets no result when it comes after 21.
    def test_the_wait_for_the_publication_does_not_count_toward_the_limit_of_the_head(self) -> None:
        self.script.write_text("import sys, time; time.sleep(1 if sys.argv[2] == 'platform' else 0)")

        for late, minutes, expected in (("artifact", 19, Mark.PASSED), ("download", 19, Mark.PASSED),
            ("artifact", 21, Mark.LOST)):
            with self.subTest(late=late, minutes=minutes), self.clock() as clock:
                # Ends its first call the minutes later, and finds the publication at the second one.
                def answer(*_: object) -> int | None:
                    clock.append(minutes * 60)
                    self.hub.artifact.side_effect = lambda *_: 5

                test_head.check_out.side_effect = lambda *_: clock.append(40 * 60)
                self.hub.artifact.side_effect = lambda *_: 5
                getattr(self.hub, late).side_effect = answer
                self.assertIs(expected, self.result()[0])
                self.hub.download.side_effect = None

    # The desktop part fails. The platform part runs only when the publication is there at the first look.
    def test_a_head_that_failed_on_the_mac_does_not_wait_for_the_publication(self) -> None:
        self.script.write_text(failing((Note.FAILED, "PART")))

        for artifact, failed in ((None, "desktop"), (5, "desktop, platform")):
            with self.subTest(artifact=artifact):
                self.hub.artifact.reset_mock()
                self.hub.artifact.return_value = artifact
                self.assertEqual((Mark.FAILED, f"Failed: {failed}"), self.result())
                self.assertEqual(1, self.hub.artifact.call_args_list.count(mock.call(7, PUBLICATION)))

    # Another test of the head is red. A publication that is there gets used, and one that is missing is not waited for.
    def test_a_head_that_failed_elsewhere_does_not_wait_for_the_publication(self) -> None:
        self.hub.pull_requests = lambda: [replace(TESTED, tests=TestsState.RED)]

        for artifact, expected in ((None, Mark.LOST), (5, Mark.PASSED)):
            with self.subTest(artifact=artifact), mock.patch.object(test_head, "LOOK_SECONDS", 0):
                # The second question is the one for the page report scripts, once the publication is there.
                self.hub.artifact.side_effect = [artifact, None]
                self.assertIs(expected, self.result()[0])

    # Git fails at the checkout, and then GitHub at a look at the Tests run. Neither counts as a failure of the head.
    def test_a_fault_outside_the_tests_is_no_result(self) -> None:
        test_head.check_out.side_effect = FAILURE
        self.assertIs(Mark.LOST, self.result()[0])
        test_head.check_out.side_effect = None
        self.hub.has_ended.side_effect = FAILURE
        self.assertIs(Mark.LOST, self.result()[0])

    # A failed step fails the head. After a failed download the head gets no result.
    def test_a_failed_step_counts_and_a_failed_download_does_not(self) -> None:
        self.hub.artifact.return_value = None

        for notes, expected in (([(Note.FAILED, "Publish")], (Mark.FAILED, "Failed: Publish")),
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