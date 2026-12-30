# Usage: python3 -B .github/checks/platform-tests/live_errors.py
# Live tests of what the published desktop app writes to its error log and shows when it cannot start or when nothing
# reads its output. host-questions tests the errors of an app that starts. Each test here starts the app that
# DESKTOP_APP names with a fault in its surroundings. An error has to stand in the error log once, with its time. The
# tests run on each system, on Linux in the session that linux_session.sh starts and on macOS with the Accessibility
# permission, and need psutil from PyPI.
import subprocess
import sys
import unittest
from pathlib import Path

from desktop.app_messages import OK, app_messages
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.live_run import run_live_tests
from desktop.saving_result import SavingResult
from driver.app_data import app_data_folder, web_views_folder
from driver.clock import Clock
from driver.desktop_executable import desktop_executable
from driver.error_log import marked_error_log
from driver.launched_process import LaunchedProcess
from driver.phases import SPLASH_SHOWN
from driver.synchronizer import wait_until
from driver.systems import WINDOWS

# What the error log says when nothing takes the output of the app any more.
NO_READER = "The standard output of the app takes no more lines"

# What the message says when the start fails, and the exit code of the app after it.
NOT_STARTED = "Palworld Randomizer could not start."
NOT_WRITTEN = "The app cannot write to"
FAILED = 1

# The time at the start of an entry of the error log.
TIME = r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\dZ\n"

# The seconds in which a second entry of the same error would come.
SECOND_ENTRY_SECONDS = 2

# The seconds after which the run counts as stuck.
RUN_SECONDS = 600


# An app that cannot write to its data folder.
class FailedStartTests(unittest.TestCase):
    # Makes sure that the data folder is there.
    def setUp(self) -> None:
        self.clock = Clock()
        app_data_folder().mkdir(parents=True, exist_ok=True)

    # Puts a file in the place of the folder until the test ends, so that nothing can be written into the folder. On
    # Windows an app that ended just now can still use the folder for a moment.
    def block(self, folder: Path) -> None:
        kept = folder.with_name(f"{folder.name}-kept")

        # Whether the folder is out of the way.
        def move() -> bool:
            try:
                folder.rename(kept)
            except FileNotFoundError:
                return True
            except PermissionError:
                return False

            self.addCleanup(kept.rename, folder)
            return True

        wait_until(self.clock, "move the folder away", f"no folder {folder}", move, bool, WAIT_SECONDS)
        self.addCleanup(folder.unlink)
        folder.touch()

    # Starts the app, checks that its message says what went wrong and clicks the button, and checks that the app then
    # ends and wrote the reason to its output.
    def check_failed_start(self) -> None:
        app = LaunchedProcess(desktop_executable())
        app.start()
        self.addCleanup(app.stop)
        messages = app_messages(app.process_id, self.clock, self.addCleanup)

        try:
            text, buttons = messages.wait_for_message(START_SECONDS)
            self.assertIn(NOT_STARTED, text)
            self.assertIn(NOT_WRITTEN, text)
            messages.click(buttons[OK])
            self.assertEqual(FAILED, app.wait(WAIT_SECONDS))
        finally:
            print(f"Output of the app:\n{app.output()}", flush=True)

        self.assertIn(f"{NOT_STARTED} {NOT_WRITTEN}", app.output())

    # An app without a data folder says why it cannot start, and ends.
    def test_a_start_without_a_data_folder_says_why_it_fails(self) -> None:
        self.block(app_data_folder())
        self.check_failed_start()

    # An app that cannot start but can write its error log says there too why.
    @unittest.skipUnless(sys.platform == WINDOWS, "On Linux and macOS the app itself writes nothing else.")
    def test_a_failed_start_is_logged(self) -> None:
        self.block(web_views_folder())
        log = marked_error_log()
        self.check_failed_start()
        entry, = log.new_entries()
        self.assertRegex(entry, TIME)
        self.assertEqual(1, entry.count(f"{NOT_STARTED} {NOT_WRITTEN}"))


# An app whose output nothing reads any more.
class UnreadOutputTests(unittest.TestCase):
    # The app goes on when the program that started it closes its standard output and its standard error, and the error
    # log says so once.
    def test_the_app_goes_on_without_a_reader_of_its_output(self) -> None:
        clock = Clock()
        log = marked_error_log()
        app = subprocess.Popen([desktop_executable()], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.addCleanup(app.wait)
        self.addCleanup(app.kill)

        # The entries of the error log that say so.
        def told() -> list[str]:
            return [entry for entry in log.new_entries() if NO_READER in entry]

        # Fails when the app ended.
        def check_app() -> None:
            self.assertIsNone(app.poll(), "The app ended.")

        with app.stdout:
            self.assertTrue(any(SPLASH_SHOWN.encode() in line for line in app.stdout), "The app showed no splash.")

        wait_until(clock, "close the output of the app", f"{NO_READER!r} in the error log", told, bool,
            START_SECONDS, check_app)
        clock.sleep(SECOND_ENTRY_SECONDS)
        check_app()
        self.assertEqual(1, len(told()))


if __name__ == "__main__":
    run_live_tests(RUN_SECONDS, result_class=SavingResult)
