# Contract tests of the arguments with which the macOS driver starts the app.
import sys
import unittest
from pathlib import Path

from driver.clock import Clock
from macos.launched_process import LaunchedProcess
from macos.mac_desktop import TEXT_CHECKS_OFF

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
