# Live tests of what the published desktop app does once its page cannot go on. A test ends the process of the page, as
# a crash does, or freezes it, as an endless loop does, or takes the web view from the app before its start. Each starts
# the app that DESKTOP_APP names and reads and answers the message that the app then shows outside of its page. They
# need psutil from PyPI, on Linux the session that linux_session.sh starts and on macOS the Accessibility permission.
# More tests look at apps that start together or right after one that ended, whose web views share a folder or, on
# Windows, take one each.
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import psutil

from desktop.app_messages import OK, app_messages
from desktop.app_processes import (BROWSER_LOCK, FOLDER_ARGUMENT, app_processes, browser_processes, dotnet_programs,
    page_folders, page_processes)
from desktop.kept_files import keep_game_files
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.live_run import run_live_tests
from desktop.saving_result import SavingResult
from driver.clock import Clock
from driver.desktop_executable import desktop_executable
from driver.error_log import marked_error_log
from driver.launched_process import LaunchedProcess
from driver.phases import APP_ANSWERED, UI_SHOWN
from driver.processes import end_processes
from driver.synchronizer import wait_until
from driver.systems import MAC, WINDOWS

NO_ANSWER = "Palworld Randomizer does not respond."
RESTART = "Restart"
WAIT = "Wait"
PAGE_ENDED = "The process of the page ended."

# Why the tests of the folder run on Windows alone.
ONE_FOLDER = "On Linux and macOS running apps share a folder."

# The environment variable that names the one folder in which WebView2 is looked for, and what the message of Tauri
# without WebView2 says.
WEBVIEW_FOLDER = "WEBVIEW2_BROWSER_EXECUTABLE_FOLDER"
WEBVIEW_NAME = "WebView2 Runtime"
WEBVIEW_ADDRESS = "https://developer.microsoft.com/en-us/microsoft-edge/webview2"

# The seconds after which the run counts as stuck.
RUN_SECONDS = 400
STOP_SECONDS = 10
# The host waits 10 seconds for the answer of a page that ran, and 60 for the UI of one that starts.
MESSAGE_SECONDS = 25
START_MESSAGE_SECONDS = 75
# Longer than the host takes to notice that a page hangs again: it asks 2 seconds after an answer and waits 10.
QUIET_SECONDS = 15
# The time between two looks for a page to freeze, and the time after the first one in which further ones can start.
POLL_SECONDS = 0.01
MORE_PAGES_SECONDS = 1


# A test that starts the desktop app once or more, waits for what the apps write and ends them all.
class StartedAppsTestCase(unittest.TestCase):
    # Lets the app start with two game files that the user chose before, and notes how long the error log is.
    def setUp(self) -> None:
        keep_game_files()
        self.clock = Clock()
        self.executable = desktop_executable()
        self.apps: list[LaunchedProcess] = []
        self.log = marked_error_log()
        self.addCleanup(self.stop_all)

    # Ends every process of the app, also of one that the app started in its place, and waits until all are gone.
    def stop_all(self) -> None:
        for number in range(len(self.apps)):
            print(f"Output of the app:\n{self.written(number)}", flush=True)

        self.assertEqual([], end_processes(app_processes(self.executable), STOP_SECONDS))

        # psutil saw the apps end. Python warns of a process when the object that started it did not see that too.
        for app in self.apps:
            app.stop()

        if sys.platform == MAC:
            self.close_messages()

    # Closes the messages that the ended apps left open. macOS keeps those, and the next test would read one as the
    # message of its own app.
    def close_messages(self) -> None:
        messages = app_messages(0, self.clock, self.addCleanup)

        # Clicks the button that leaves the app running in a message that stands still, and returns whether it did.
        def close() -> bool:
            button = messages.buttons().get(WAIT)

            if button is not None:
                messages.click(button)

            return button is not None

        wait_until(self.clock, "close the messages", "no message of an ended app", close, lambda closed: not closed,
            WAIT_SECONDS)

    # Starts the app with its output in a new file, which an app that takes its place goes on with.
    def start(self) -> psutil.Process:
        self.apps.append(LaunchedProcess(self.executable))
        self.apps[-1].start()
        return psutil.Process(self.apps[-1].process_id)

    # The output of the app of this number.
    def written(self, number: int) -> str:
        return self.apps[number].output()

    # How often an app wrote to its output that its whole UI shows.
    def shown_times(self) -> int:
        return sum(self.written(number).count(UI_SHOWN) for number in range(len(self.apps)))

    # Waits until the whole UI of the app and of each one started in its place has shown.
    def wait_for_ui(self, times: int) -> None:
        wait_until(self.clock, "show the UI", f"{times} times the line {UI_SHOWN!r}", self.shown_times,
            lambda shown: shown == times, START_SECONDS)


# The desktop app whose page ends or hangs.
class RecoveryTests(StartedAppsTestCase):
    # Waits until the program that a page started has answered as many times.
    def wait_for_program(self, times: int) -> None:
        wait_until(self.clock, "start the program", f"{times} times the line {APP_ANSWERED!r}",
            lambda: self.written(-1).count(APP_ANSWERED), lambda answered: answered == times, START_SECONDS)

    # Waits until the error log holds as many new entries with the text.
    def wait_for_errors(self, text: str, count: int) -> None:
        wait_until(self.clock, "log the error", f"{count} entries with {text!r}",
            lambda: self.error_count(text), lambda found: found == count, WAIT_SECONDS)

    # The number of new entries of the error log with the text.
    def error_count(self, text: str) -> int:
        return sum(text in entry for entry in self.log.new_entries())

    # Freezes the pages of the app, as an endless loop does, and returns their processes.
    def freeze(self, app: psutil.Process) -> list[psutil.Process]:
        pages = page_processes(app)
        self.assertNotEqual([], pages)

        for page in pages:
            page.suspend()

        return pages

    # Waits until the app says that it does not respond and logs it, which is the entry of this number, chooses the
    # restart and waits until the app is gone.
    def restart(self, app: psutil.Process, limit_seconds: float, entries: int = 1) -> None:
        messages = app_messages(app.pid, self.clock, self.addCleanup)
        text, buttons = messages.wait_for_message(limit_seconds)
        self.assertIn(NO_ANSWER, text)
        self.assertEqual({RESTART, WAIT}, buttons.keys())
        self.wait_for_errors(NO_ANSWER, entries)
        messages.click(buttons[RESTART])
        self.assertEqual(0, app.wait(WAIT_SECONDS))

    # Restarts the app and checks that the one in its place shows its whole UI, as the time of this number.
    def check_restart(self, app: psutil.Process, limit_seconds: float, times: int) -> None:
        self.restart(app, limit_seconds)
        self.wait_for_ui(times)

    # On macOS the app loads a page that ended again without a question, and notes that. The program of the old page
    # ends, and the new page starts its own one and answers the host.
    @unittest.skipUnless(sys.platform == MAC, "Only macOS tells the app that its page ended.")
    def test_an_ended_page_is_loaded_again(self) -> None:
        app = self.start()
        self.wait_for_program(1)
        before = dotnet_programs(app)
        self.assertEqual(1, len(before))

        for page in page_processes(app):
            page.kill()

        self.wait_for_errors(PAGE_ENDED, 1)
        self.wait_for_ui(2)
        self.wait_for_program(2)
        after = dotnet_programs(app)
        self.assertEqual(1, len(after), f"{before} ran for the old page, and {after} run for the new one.")
        self.assertNotEqual(before, after)
        self.clock.sleep(QUIET_SECONDS)
        self.assertTrue(self.apps[-1].is_running())
        self.assertEqual(0, self.error_count(NO_ANSWER))

    # An app whose page ended offers a restart, which brings a working page.
    @unittest.skipIf(sys.platform == MAC, "macOS tells the app that its page ended, and the app loads it again.")
    def test_an_ended_page_leads_to_a_restart(self) -> None:
        app = self.start()
        self.wait_for_ui(1)
        pages = page_processes(app)
        self.assertNotEqual([], pages)

        for page in pages:
            page.kill()

        self.check_restart(app, MESSAGE_SECONDS, 2)

    # An app whose page hangs stays when the user waits, and shows no further message once the page goes on. When the
    # page hangs again, the app offers a restart, which brings a working page.
    def test_a_frozen_page_goes_on_or_leads_to_a_restart(self) -> None:
        app = self.start()
        self.wait_for_ui(1)
        pages = self.freeze(app)
        messages = app_messages(app.pid, self.clock, self.addCleanup)
        _, buttons = messages.wait_for_message(MESSAGE_SECONDS)

        for page in pages:
            page.resume()

        messages.click(buttons[WAIT])
        self.clock.sleep(QUIET_SECONDS)
        self.assertEqual([], messages.controls())
        self.assertTrue(self.apps[-1].is_running())
        self.assertEqual(1, self.error_count(NO_ANSWER))
        self.freeze(app)
        self.restart(app, MESSAGE_SECONDS, 2)
        self.wait_for_ui(2)

    # An app whose page hangs before its UI shows does not keep its splash, but offers a restart.
    def test_a_frozen_start_leads_to_a_restart(self) -> None:
        app = self.start()
        shown = threading.Event()
        frozen: set[psutil.Process] = set()

        # Freezes each page of the app as soon as its process runs.
        def freeze() -> None:
            while not shown.wait(POLL_SECONDS):
                for page in set(page_processes(app)) - frozen:
                    page.suspend()
                    frozen.add(page)

        freezer = threading.Thread(target=freeze)
        freezer.start()

        try:
            wait_until(self.clock, "freeze the page", "a frozen page", lambda: len(frozen), lambda count: count > 0,
                START_SECONDS)
            self.clock.sleep(MORE_PAGES_SECONDS)
        finally:
            shown.set()
            freezer.join()

        self.assertEqual(0, self.shown_times())
        self.check_restart(app, START_MESSAGE_SECONDS, 1)


# The web view that the desktop app takes at its start: its folder, and none at all.
class WebViewTests(StartedAppsTestCase):
    # An app that starts while the browser process of an ended one still runs takes another folder at once. A start
    # after the end of that process takes the first folder again, so that the folders do not pile up.
    @unittest.skipUnless(sys.platform == WINDOWS, ONE_FOLDER)
    def test_a_start_does_not_wait_for_an_old_browser(self) -> None:
        app = self.start()
        self.wait_for_ui(1)
        folders = page_folders()
        browsers = browser_processes(app)
        self.assertNotEqual([], browsers)

        for browser in browsers:
            browser.suspend()

        app.kill()
        app.wait(WAIT_SECONDS)
        self.start()
        self.wait_for_ui(2)
        self.assertEqual(1, len(page_folders() - folders))
        self.stop_all()
        self.start()
        self.wait_for_ui(3)
        self.assertEqual(folders, page_folders())

    # Apps that start at the same moment all show their UI, also when they take the same folder.
    @unittest.skipIf(sys.platform == MAC, "macOS draws no page in a window that another one covers.")
    def test_apps_that_start_together_show_their_ui(self) -> None:
        self.start()
        self.start()
        self.wait_for_ui(2)

    # An app takes a folder in which a power cut left the file of the browser process.
    @unittest.skipUnless(sys.platform == WINDOWS, ONE_FOLDER)
    def test_a_start_after_a_power_cut_takes_the_same_folder(self) -> None:
        self.start()
        self.wait_for_ui(1)
        folder, = page_folders()
        self.stop_all()
        lock = Path(folder.removeprefix(FOLDER_ARGUMENT), BROWSER_LOCK)
        self.assertFalse(lock.exists())
        lock.touch()
        self.start()
        self.wait_for_ui(2)
        self.assertEqual({folder}, page_folders())

    # On Windows without WebView2 the app says what is missing and where to get it, and ends with that message.
    @unittest.skipUnless(sys.platform == WINDOWS, "Linux and macOS bring their web view with the system.")
    def test_a_start_without_webview2_says_what_to_install(self) -> None:
        with (tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {WEBVIEW_FOLDER: empty})):
            app = self.start()
            messages = app_messages(app.pid, self.clock, self.addCleanup)
            text, buttons = messages.wait_for_message(WAIT_SECONDS)
            self.assertIn(WEBVIEW_NAME, text)
            self.assertIn(WEBVIEW_ADDRESS, text)
            messages.click(buttons[OK])
            self.assertNotEqual(0, app.wait(WAIT_SECONDS))


if __name__ == "__main__":
    run_live_tests(RUN_SECONDS, result_class=SavingResult)
