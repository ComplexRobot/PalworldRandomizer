# Contract tests of how the desktop drivers start an app and end it: its arguments, its output, an executable that does
# not start and a process that keeps running.
import sys
import unittest
from pathlib import Path
from unittest import mock

from driver.driver_error import DriverError
from driver.launched_process import LaunchedProcess
from fakes.sleeping_program import SLEEP
from macos.text_checks import TEXT_CHECKS_OFF

PRINT_ARGUMENTS = "import sys; print(sys.argv[1:])"
LIMIT_SECONDS = 60


# The start and the end of an executable with arguments.
class LaunchedProcessTests(unittest.TestCase):
    # The process receives the arguments in their order, and its output is empty before the start.
    def test_the_process_receives_its_arguments(self) -> None:
        process = LaunchedProcess(Path(sys.executable), ("-c", PRINT_ARGUMENTS, *TEXT_CHECKS_OFF))
        self.assertEqual("", process.output())
        process.start()
        self.addCleanup(process.stop)

        self.assertEqual(0, process.wait(LIMIT_SECONDS))
        self.assertEqual(f"{list(TEXT_CHECKS_OFF)}", process.output().strip())

    # A fault: the executable is missing or cannot be started. The start fails as every call of a driver does.
    def test_an_executable_that_does_not_start_fails_as_a_driver_does(self) -> None:
        with self.assertRaises(DriverError):
            LaunchedProcess(Path("missing")).start()

        with (mock.patch("subprocess.Popen", side_effect=PermissionError("denied")),
            self.assertRaisesRegex(DriverError, "could not start .*: denied")):
            LaunchedProcess(Path(sys.executable)).start()

    # A fault: the process does not end by itself. The wait for its end fails, and a stop ends it.
    def test_a_process_that_keeps_running_fails_the_wait_and_ends_with_a_stop(self) -> None:
        process = LaunchedProcess(Path(sys.executable), ("-c", SLEEP))
        process.start()
        self.addCleanup(process.stop)

        with self.assertRaisesRegex(DriverError, "still ran after 0.1 seconds"):
            process.wait(0.1)

        self.assertTrue(process.is_running())
        process.stop()
        self.assertFalse(process.is_running())

        with self.assertRaisesRegex(DriverError, "the app exited with code"):
            process.require_running()
