# Contract tests of the state that a failed test of the desktop app saves. A program of Python stands for the app, the
# debugger or the sampler of the system reads it, and a stand-in takes the place of psutil, which the job of these tests
# lacks on Linux and Windows.
import io
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from driver.session import Session
from driver.step_failure import StepFailure
from driver.systems import MAC, WINDOWS
from fakes.fake_target import FakeTarget
from fakes.sleeping_program import SLEEP

psutil = mock.Mock(Error=ProcessLookupError)

with mock.patch.dict(sys.modules, {"psutil": psutil}):
    from desktop import app_state, saving_result

# The ending of the file with the state of a process, and what stands in it: the first letters of a dump, the heading of
# the stacks of sample and the innermost function in those of LLDB.
ENDING, CONTENT = {WINDOWS: (".dmp", b"MDMP"), MAC: (".txt", b"Call graph:")}.get(sys.platform, (".txt", b"frame #0"))

FAILURE = StepFailure("add a tab", "2 tabs", "1")


# The state of an app whose test fails.
class AppStateTests(unittest.TestCase):
    # Starts the program and lets the driver take it for the only process of the app.
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve() / "app-state"
        self.app = subprocess.Popen([sys.executable, "-c", SLEEP])
        self.addCleanup(self.app.wait)
        self.addCleanup(self.app.kill)
        process = mock.Mock(pid=self.app.pid)
        process.name.return_value = "app"
        process.cmdline.return_value = []

        for patch in (mock.patch.object(app_state, "whole_apps", return_value=[process]),
            mock.patch.dict(os.environ, {"DESKTOP_APP": sys.executable, "APP_STATE": str(self.folder)})):
            patch.start()
            self.addCleanup(patch.stop)

    # Fails a case on fakes that saves the state of the program, checks that its own failure reaches the caller, and
    # returns the evidence.
    def fail_a_case(self) -> str:
        fake = FakeTarget()
        output = io.StringIO()
        target = replace(fake.target, save_state=app_state.save_app_state)

        with self.assertRaises(StepFailure) as raised, Session("add a tab", target, fake.clock, output):
            raise FAILURE

        self.assertIs(FAILURE, raised.exception)
        return output.getvalue()

    # The first failed case saves the stacks of the running program and the app. A second one saves nothing more.
    def test_the_first_failed_case_alone_saves_the_state(self) -> None:
        state = self.folder / f"app-{self.app.pid}{ENDING}"
        evidence = self.fail_a_case()
        self.assertIn(state.name, evidence)
        self.assertNotIn("The program for", evidence)
        self.assertIn(CONTENT, state.read_bytes())
        self.assertTrue((self.folder / Path(sys.executable).resolve().name).is_file())
        self.assertIsNone(self.app.poll())
        saved = {file: file.stat().st_mtime_ns for file in self.folder.iterdir()}

        self.assertIn("None, because the first failed test alone saves the state", self.fail_a_case())

        self.assertEqual(saved, {file: file.stat().st_mtime_ns for file in self.folder.iterdir()})

    # A fault: the system lacks the program that reads a process. The evidence says so.
    def test_a_missing_program_leaves_the_failure_of_the_case(self) -> None:
        with mock.patch.object(app_state, "_command", return_value=["no-such-program"]):
            self.assertIn("could not be read: the state of the app could not be saved: ", self.fail_a_case())

    # A fault: that program hangs. It ends at the limit, and the evidence says so.
    def test_a_program_that_hangs_ends_at_the_limit(self) -> None:
        with (mock.patch.object(app_state, "_command", return_value=[sys.executable, "-c", SLEEP]),
            mock.patch.object(app_state, "LIMIT_SECONDS", 0.1)):
            self.assertIn("still ran after 0.1 seconds", self.fail_a_case())

    # A fault: no app runs any more. The evidence says so, and a later failure can still save its state.
    def test_a_failure_without_an_app_saves_nothing(self) -> None:
        app_state.whole_apps.return_value = []
        self.assertIn("could not be read: no app runs", self.fail_a_case())
        self.assertFalse(self.folder.exists())

    # The result of a test without a session saves the state before the cleanups of the test end its app.
    def test_a_test_without_a_session_saves_the_state_before_its_cleanups(self) -> None:
        events = []

        # A test that fails and then cleans up.
        def fail() -> None:
            case.addCleanup(events.append, "clean up")
            raise FAILURE

        case = unittest.FunctionTestCase(fail)
        runner = unittest.TextTestRunner(io.StringIO(), resultclass=saving_result.SavingResult)

        with mock.patch.object(saving_result, "save_app_state", side_effect=lambda: events.append("save")):
            result = runner.run(case)

        self.assertEqual((["save", "clean up"], 1), (events, len(result.failures)))


if __name__ == "__main__":
    unittest.main()