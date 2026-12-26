# Contract tests of the commands of the system that the drivers run: each way in which one fails is a DriverError, which
# fails one case and leaves the others to run.
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from driver.commands import run_command
from driver.driver_error import DriverError
from fakes.sleeping_program import SLEEP
from macos.visible_area import read_visible_area

LIMIT_SECONDS = 60


# The commands, run by the Python of the tests.
class CommandTests(unittest.TestCase):
    # A command returns what it printed, and gets the environment.
    def test_a_command_returns_its_output(self) -> None:
        self.assertEqual("pal", run_command([sys.executable, "-c", "print('pal', end='')"], LIMIT_SECONDS))

        with mock.patch("subprocess.run") as run:
            run_command(["tool"], LIMIT_SECONDS, {"NAME": "pal"})

        self.assertEqual({"NAME": "pal"}, run.call_args.kwargs["env"])

    # A fault: the command complains and exits with another code than 0. The failure names both.
    def test_a_command_that_fails_names_its_code_and_its_complaint(self) -> None:
        with self.assertRaisesRegex(DriverError, "exited with code 3: no pal"):
            run_command([sys.executable, "-c", "import sys; sys.stderr.write('no pal'); sys.exit(3)"], LIMIT_SECONDS)

    # A fault: the command runs too long or cannot start.
    def test_a_command_that_hangs_or_does_not_start_fails_as_a_driver_does(self) -> None:
        with self.assertRaisesRegex(DriverError, "still ran after 0.1 seconds"):
            run_command([sys.executable, "-c", SLEEP], 0.1)

        with self.assertRaisesRegex(DriverError, "could not be started"):
            run_command([Path("missing")], LIMIT_SECONDS)

    # A fault: osascript hangs or fails while the driver of macOS asks for the free area of the screen.
    def test_a_failing_osascript_fails_as_a_driver_does(self) -> None:
        for error in (subprocess.TimeoutExpired("osascript", 10),
            subprocess.CalledProcessError(1, "osascript", "", "")):
            with (self.subTest(error=error), mock.patch("subprocess.run", side_effect=error),
                self.assertRaisesRegex(DriverError, "osascript")):
                read_visible_area()
