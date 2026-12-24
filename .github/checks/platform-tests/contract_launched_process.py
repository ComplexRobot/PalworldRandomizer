# Contract tests of how the macOS driver starts the app: its arguments, and an executable that does not start.
import sys
import unittest
from pathlib import Path
from unittest import mock

from driver.clock import Clock
from driver.driver_error import DriverError
from macos.launched_process import LaunchedProcess
from macos.mac_target import TEXT_CHECKS_OFF

PRINT_ARGUMENTS = "import sys; print(sys.argv[1:])"


# The start of an executable with arguments.
class LaunchedProcessTests(unittest.TestCase):
    # The process receives the arguments in their order.
    def test_the_process_receives_its_arguments(self) -> None:
        process = LaunchedProcess(Path(sys.executable), ("-c", PRINT_ARGUMENTS, *TEXT_CHECKS_OFF))
        process.start()
        self.addCleanup(process.stop)

        while process.exit_code() is None:
            Clock().sleep(0.05)

        self.assertEqual(f"{list(TEXT_CHECKS_OFF)}", process.output().strip())

    # A fault: the executable is missing or cannot be started. The start fails as every call of a driver does.
    def test_an_executable_that_does_not_start_fails_as_a_driver_does(self) -> None:
        with self.assertRaises(DriverError):
            LaunchedProcess(Path("missing"), ()).start()

        with (mock.patch("subprocess.Popen", side_effect=PermissionError("denied")),
            self.assertRaisesRegex(DriverError, "could not start .*: denied")):
            LaunchedProcess(Path(sys.executable), ()).start()
