# Live tests of what the published desktop app does once its page cannot go on. A test ends the process of the page, as
# a crash does, or freezes it, as an endless loop does, or takes the web view from the app before its start. Each starts
# the app that DESKTOP_APP names and reads and answers the message that the app then shows outside of its page. They
# need psutil from PyPI, on Linux the session that linux_session.sh starts and on macOS the Accessibility permission.
# More tests on Windows look at the folder that the web view of the app takes when an earlier one still uses its folder
# or left a file behind there.
import contextlib
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import psutil

from desktop.dotnet_program import PROGRAM
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.live_run import run_live_tests
from desktop.this_system import this_system
from driver.app_data import error_log_path
from driver.clock import Clock
from driver.desktop_executable import desktop_executable
from driver.error_log import ErrorLog
from driver.phases import APP_ANSWERED, UI_SHOWN
from driver.processes import end_processes
from driver.synchronizer import wait_until
from driver.systems import MAC, WINDOWS

NO_ANSWER = "Palworld Randomizer does not respond."
RESTART = "Restart"
WAIT = "Wait"
OK = "OK"
PAGE_ENDED = "The process of the page ended."

# Why the tests of the folder run on Windows alone.
ONE_FOLDER = "On Linux and macOS running apps share a folder."

# The process that runs a page and, on Windows, its argument, which the other processes of WebView2 lack.
PAGE_PROCESS = {WINDOWS: "msedgewebview2.exe", MAC: "com.apple.WebKit.WebContent"}.get(sys.platform,
    "WebKitWebProcess")
PAGE_ARGUMENT = "--type=renderer"

# The start of the argument that the browser process of WebView2 alone lacks.
KIND_ARGUMENT = "--type="

# The argument of a process of WebView2 that names the folder of its page, and the file in that folder which the browser
# process holds open.
FOLDER_ARGUMENT = "--user-data-dir="
BROWSER_LOCK = "lockfile"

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
POLL_SECONDS = 0.01

# Two programs of Windows that run until the test ends them, and their names in a list of processes.
FIRST_PROGRAM = ["ping", "-n", "60", "127.0.0.1"]
FIRST_NAME = "PING.EXE"
NEXT_PROGRAM = ["cmd", "/c", "pause"]
NEXT_NAME = "cmd.exe"
# Windows mostly gives the number of an ended process to one of the next 700. Of this many ended processes at least one
# number comes back to a process of the test, and not to one of the system.
ENDED_PROCESSES = 20
MOST_PROCESSES = 5000


# Whether the process runs a page.
def runs_page(process: psutil.Process) -> bool:
    try:
        return process.name() == PAGE_PROCESS and (sys.platform != WINDOWS or PAGE_ARGUMENT in process.cmdline())
    except psutil.Error:
        return False


# The processes that run the pages of the app: among those that the app started, or on macOS, which starts them itself,
# among those that are younger than the app.
def page_processes(app: psutil.Process) -> list[psutil.Process]:
    try:
        if sys.platform == MAC:
            return [process for process in running_processes() if runs_page(process)
                and process.create_time() >= app.create_time()]

        return [process for process in app.children(recursive=True) if runs_page(process)]
    except psutil.NoSuchProcess:
        return []


# The .NET programs that the pages of the app started and that still run.
def programs(app: psutil.Process) -> list[psutil.Process]:
    return [process for process in app.children() if process.name() == PROGRAM]


# The browser processes of WebView2 among those that the app started. Each uses the folder of its page.
def browser_processes(app: psutil.Process) -> list[psutil.Process]:
    return [process for process in app.children(recursive=True) if process.name() == PAGE_PROCESS
        and not any(argument.startswith(KIND_ARGUMENT) for argument in process.cmdline())]


# The running processes, each with its own name. process_iter() of psutil keeps the names of its last list, also when
# those processes ended and Windows gave their numbers to other ones.
def running_processes() -> list[psutil.Process]:
    psutil.process_iter.cache_clear()
    return list(psutil.process_iter())


# The folders of the running pages on Windows.
def page_folders() -> set[str]:
    return {argument for process in running_processes() if runs_page(process) for argument in process.cmdline()
        if argument.startswith(FOLDER_ARGUMENT)}


# Whether the process belongs to an app of the executable or to a web view of any app.
def belongs(process: psutil.Process, executable: Path) -> bool:
    try:
        return process.name() == PAGE_PROCESS or process.exe() == str(executable)
    except psutil.Error:
        return False


# The list in which these tests look for the processes of the app.
class ProcessListTests(unittest.TestCase):
    # Ends the process and waits until it is gone.
    def end(self, process: subprocess.Popen[bytes]) -> None:
        process.kill()
        process.communicate()

    # Starts processes until one has one of the numbers, and returns that number. The process runs until the test ends.
    def reuse(self, numbers: set[int]) -> int:
        for _ in range(MOST_PROCESSES):
            process = subprocess.Popen(NEXT_PROGRAM, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)

            if process.pid in numbers:
                self.addCleanup(self.end, process)
                return process.pid

            self.end(process)

        self.fail(f"Windows gave none of the numbers {numbers} to {MOST_PROCESSES} new processes.")

    # The names of the running processes by their numbers, without the processes that end before their name is read.
    def names(self) -> dict[int, str]:
        names = {}

        for process in running_processes():
            with contextlib.suppress(psutil.NoSuchProcess):
                names[process.pid] = process.name()

        return names

    # A process that has the number of an ended one shows with its own name.
    @unittest.skipUnless(sys.platform == WINDOWS, "psutil keeps the names of processes on Windows alone.")
    def test_a_process_with_a_reused_number_has_its_own_name(self) -> None:
        ended = [subprocess.Popen(FIRST_PROGRAM, stdout=subprocess.DEVNULL) for _ in range(ENDED_PROCESSES)]
        numbers = {process.pid for process in ended}
        names = self.names()
        self.assertEqual({FIRST_NAME}, {names[number] for number in numbers})

        # A number stays taken for as long as a handle of its process is open.
        while ended:
            self.end(ended.pop())

        reused = self.reuse(numbers)
        self.assertEqual(NEXT_NAME, self.names()[reused])


# The desktop app without a page that goes on.
class RecoveryTests(unittest.TestCase):
    # Chooses a new folder for the output of the apps and notes how long the error log is.
    def setUp(self) -> None:
        self.clock = Clock()
        self.system = this_system(self.clock)
        self.executable = desktop_executable()
        self.folder = Path(tempfile.mkdtemp(prefix="recovery-"))
        self.outputs: list[Path] = []
        self.log = ErrorLog(error_log_path())
        self.log.mark()
        self.addCleanup(self.stop_all)

    # Ends every process of the app, also of one that the app started in its place, and waits until all are gone.
    def stop_all(self) -> None:
        for number in range(len(self.outputs)):
            print(f"Output of the app:\n{self.written(number)}", flush=True)

        running = [process for process in running_processes() if belongs(process, self.executable)]
        self.assertEqual([], end_processes(running, STOP_SECONDS))

        if sys.platform == MAC:
            self.close_messages()

    # Closes the messages that the ended apps left open. macOS keeps those, and the next test would read one as the
    # message of its own app.
    def close_messages(self) -> None:
        messages = self.system.messages(0)

        # Clicks the button that leaves the app running in a message that stands still, and returns whether it did.
        def close() -> bool:
            button = messages.buttons().get(WAIT)

            if button is not None:
                messages.click(button)

            return button is not None

        wait_until(self.clock, "close the messages", "no message of an ended app", close, lambda closed: not closed,
            WAIT_SECONDS)

    # Starts the app with its output in a new file, which an app that takes its place goes on with.
    def start(self) -> psutil.Popen:
        self.outputs.append(self.folder / f"output-{len(self.outputs)}.txt")

        with self.outputs[-1].open("wb") as output:
            return psutil.Popen([self.executable], stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)

    # The output in the file of this number.
    def written(self, number: int) -> str:
        return self.outputs[number].read_text("utf-8", errors="replace")

    # How often an app wrote to its output that its whole UI shows.
    def shown_times(self) -> int:
        return sum(self.written(number).count(UI_SHOWN) for number in range(len(self.outputs)))

    # Waits until the whole UI of the app and of each one started in its place has shown.
    def wait_for_ui(self, times: int) -> None:
        wait_until(self.clock, "show the UI", f"{times} times the line {UI_SHOWN!r}", self.shown_times,
            lambda shown: shown == times, START_SECONDS)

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
    def freeze(self, app: psutil.Popen) -> list[psutil.Process]:
        pages = page_processes(app)
        self.assertNotEqual([], pages)

        for page in pages:
            page.suspend()

        return pages

    # Waits until the app says that it does not respond and logs it, which is the entry of this number, chooses the
    # restart and waits until the app is gone.
    def restart(self, app: psutil.Popen, limit_seconds: float, entries: int = 1) -> None:
        messages = self.system.messages(app.pid)
        text, buttons = messages.wait_for_message(limit_seconds)
        self.assertIn(NO_ANSWER, text)
        self.assertEqual({RESTART, WAIT}, buttons.keys())
        self.wait_for_errors(NO_ANSWER, entries)
        messages.click(buttons[RESTART])
        self.assertEqual(0, app.wait(WAIT_SECONDS))

    # Restarts the app and checks that the one in its place shows its whole UI, as the time of this number.
    def check_restart(self, app: psutil.Popen, limit_seconds: float, times: int) -> None:
        self.restart(app, limit_seconds)
        self.wait_for_ui(times)

    # On macOS the app loads a page that ended again without a question, and notes that. The program of the old page
    # ends, and the new page starts its own one and answers the host.
    @unittest.skipUnless(sys.platform == MAC, "Only macOS tells the app that its page ended.")
    def test_an_ended_page_is_loaded_again(self) -> None:
        app = self.start()
        self.wait_for_program(1)
        before = programs(app)
        self.assertEqual(1, len(before))

        for page in page_processes(app):
            page.kill()

        self.wait_for_errors(PAGE_ENDED, 1)
        self.wait_for_ui(2)
        self.wait_for_program(2)
        after = programs(app)
        self.assertEqual(1, len(after), f"{before} ran for the old page, and {after} run for the new one.")
        self.assertNotEqual(before, after)
        self.clock.sleep(QUIET_SECONDS)
        self.assertIsNone(app.poll())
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
        messages = self.system.messages(app.pid)
        _, buttons = messages.wait_for_message(MESSAGE_SECONDS)

        for page in pages:
            page.resume()

        messages.click(buttons[WAIT])
        self.clock.sleep(QUIET_SECONDS)
        self.assertEqual([], messages.controls())
        self.assertIsNone(app.poll())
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
            self.clock.sleep(1)
        finally:
            shown.set()
            freezer.join()

        self.assertEqual(0, self.shown_times())
        self.check_restart(app, START_MESSAGE_SECONDS, 1)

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
            messages = self.system.messages(app.pid)
            text, buttons = messages.wait_for_message(WAIT_SECONDS)
            self.assertIn(WEBVIEW_NAME, text)
            self.assertIn(WEBVIEW_ADDRESS, text)
            messages.click(buttons[OK])
            self.assertNotEqual(0, app.wait(WAIT_SECONDS))


if __name__ == "__main__":
    run_live_tests(RUN_SECONDS)
