# Usage: python3 -B .github/checks/platform-tests/live_errors.py
# Live tests of what the published desktop app writes to its error log and shows when it cannot start. Each starts the
# app that DESKTOP_APP names with a fault in its surroundings. An error has to stand in the error log once, with its
# time. They run on each system, on Linux in the session that linux_session.sh starts and on macOS with the
# Accessibility permission, and need psutil from PyPI.
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import psutil

from desktop.desktop_test_case import DesktopTestCase
from desktop.dotnet_program import PROGRAM, PROGRAM_ENDED
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.live_run import run_live_tests
from desktop.this_system import this_system
from driver.app_data import DOTNET_VERSION, app_data_folder, dotnet_folder, error_log_path, web_views_folder
from driver.clock import Clock
from driver.desktop_executable import desktop_executable
from driver.error_log import ErrorLog
from driver.phases import APP_ANSWERED, SPLASH_SHOWN
from driver.synchronizer import wait_until
from driver.systems import MAC, WINDOWS

# What the error log says when the page cannot read the folder with its .NET.
NOT_READ = "failed to read directory"

# What the error log says when a test ended the .NET program or that program crashed.
KILLED = PROGRAM_ENDED + ("ended with the exit code" if sys.platform == WINDOWS else "was ended by the signal")

# What the error log says when the app cannot remove the file that a web view holds open, and the path of that file in
# the numbered folder of a web view.
NOT_REMOVED = "The app cannot remove"
BROWSER_LOCK = Path("EBWebView", "lockfile")

# What the error log says when nothing takes the output of the app any more.
NO_READER = "The standard output of the app takes no more lines"

# The environment variable that names a file with code that .NET runs before the program. .NET crashes without the file.
HOOKS = "DOTNET_STARTUP_HOOKS"
MISSING_HOOK = "MissingHook.dll"

# What the message says when the start fails, the name of its button, and the exit code of the app after it.
NOT_STARTED = "Palworld Randomizer could not start."
NOT_WRITTEN = "The app cannot write to"
OK = "OK"
FAILED = 1

# The time at the start of an entry of the error log.
TIME = r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\dZ\n"

# The seconds in which a second entry of the same error would come.
REST_SECONDS = 2

# The seconds after which the run counts as stuck.
RUN_SECONDS = 600


# The error log of the app, marked at its end as it is now.
def marked_error_log() -> ErrorLog:
    log = ErrorLog(error_log_path())
    log.mark()
    return log


# The errors of an app that starts.
class LoggedErrorTests(DesktopTestCase):
    # Starts the app, waits until its .NET program answered and ends that program when the test asks for it, and checks
    # that the error log gets one entry, which starts with the time and holds the texts.
    def check_logged(self, step: str, *texts: str, has_answer: bool = False, end_program: bool = False) -> None:
        with self.session() as session:
            session.waits.expect_error(texts[0])

            if has_answer:
                self.wait_for_output(session, "start the app", APP_ANSWERED, START_SECONDS)

            if end_program:
                self.end_program()

            session.waits.wait_for_expected_errors(step, START_SECONDS)
            self.clock.sleep(REST_SECONDS)
            entry, = self.target.app.new_errors()
            print(f"The error log got this entry:\n{entry}", flush=True)
            self.assertRegex(entry, TIME)

            for text in texts:
                self.assertIn(text, entry)

    # Removes the folders of the web views. On Windows an app that ended just now can still use them for a moment.
    def remove_web_views(self) -> None:
        folders = web_views_folder()

        # Whether the folders are gone after a try to remove them.
        def remove() -> bool:
            shutil.rmtree(folders, ignore_errors=True)
            return not folders.exists()

        wait_until(self.clock, "remove the folders of the web views", f"no folder {folders}", remove, bool,
            WAIT_SECONDS)

    # Ends the one .NET program that the app started.
    def end_program(self) -> None:
        program, = [process for process in psutil.Process().children(recursive=True)
            if process.name().startswith(PROGRAM)]
        program.kill()

    # An error that the page meets before a .NET program runs reaches the error log: a file stands in the place of the
    # folder with the .NET that the app installed. The app goes on with the .NET of the computer.
    def test_an_error_of_the_page_before_the_program_runs_is_logged(self) -> None:
        folder = dotnet_folder()
        shutil.rmtree(folder, ignore_errors=True)
        self.addCleanup(shutil.rmtree, folder)
        folder.mkdir(parents=True)
        (folder / DOTNET_VERSION).touch()

        self.check_logged("start with a file in the place of a folder", NOT_READ, has_answer=True)

    # The app does not take the folder of a web view whose file the system refuses to remove. The error log says why,
    # and the app goes on with the next folder. The system refuses to remove a folder as if it were a file.
    def test_a_file_that_the_system_does_not_remove_is_logged(self) -> None:
        self.remove_web_views()
        self.addCleanup(self.remove_web_views)
        folders = web_views_folder()
        (folders / "1" / BROWSER_LOCK).mkdir(parents=True)
        self.check_logged("start with a folder in the place of a file", NOT_REMOVED, BROWSER_LOCK.name,
            has_answer=True)

        # Only WebView2 is sure to write into the folder that the app gives its web view.
        if sys.platform == WINDOWS:
            self.assertTrue((folders / "2" / BROWSER_LOCK.parent).is_dir())

    # The error log says that the .NET program ended while the app runs. The page writes this after that end.
    def test_the_end_of_the_program_is_logged(self) -> None:
        self.check_logged("end the .NET program", KILLED, has_answer=True, end_program=True)

    # The error log holds the whole crash of the .NET program in the entry about its end.
    @unittest.skipIf(sys.platform == MAC, "macOS shows a message about a crash, which would cover the later tests.")
    def test_a_crash_of_the_program_is_logged_as_one_entry(self) -> None:
        with (tempfile.TemporaryDirectory() as empty,
            mock.patch.dict(os.environ, {HOOKS: str(Path(empty, MISSING_HOOK))})):
            self.check_logged("start with a .NET program that crashes", KILLED, "Unhandled exception",
                MISSING_HOOK, "   at ")


# An app that cannot write to its data folder.
class FailedStartTests(unittest.TestCase):
    # Chooses a file for the output of the app.
    def setUp(self) -> None:
        self.clock = Clock()
        self.system = this_system(self.clock)
        self.output = Path(tempfile.mkdtemp(prefix="failed-start-"), "output.txt")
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

    # Starts the app, and ends it when it still runs at the end of the test.
    def start(self) -> subprocess.Popen[bytes]:
        with self.output.open("wb") as output:
            app = subprocess.Popen([desktop_executable()], stdin=subprocess.DEVNULL, stdout=output,
                stderr=subprocess.STDOUT)

        self.addCleanup(app.wait)
        self.addCleanup(app.kill)
        return app

    # What the app wrote to its output.
    def written(self) -> str:
        return self.output.read_text("utf-8", errors="replace")

    # Starts the app, checks that its message says what went wrong and clicks the button, and checks that the app then
    # ends and wrote the reason to its output.
    def check_failed_start(self) -> None:
        app = self.start()
        messages = self.system.messages(app.pid)

        try:
            text, buttons = messages.wait_for_message(START_SECONDS)
            self.assertIn(NOT_STARTED, text)
            self.assertIn(NOT_WRITTEN, text)
            messages.click(buttons[OK])
            self.assertEqual(FAILED, app.wait(WAIT_SECONDS))
        finally:
            print(f"Output of the app:\n{self.written()}", flush=True)

        self.assertIn(f"{NOT_STARTED} {NOT_WRITTEN}", self.written())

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


# An app whose output nothing reads any more. unittest runs these tests last, by the name of the class: on Windows, the
# click on a message in the tests before them lets the later apps come to the foreground.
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
        clock.sleep(REST_SECONDS)
        check_app()
        self.assertEqual(1, len(told()))


if __name__ == "__main__":
    run_live_tests(RUN_SECONDS)
