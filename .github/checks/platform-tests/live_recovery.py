# Live tests of what the published desktop app does once its page cannot go on. A test ends the process of the page, as
# a crash does, or freezes it, as an endless loop does, or takes the web view from the app before its start. Each starts
# the app that DESKTOP_APP names and reads and answers the message that the app then shows outside of its page. They
# need psutil from PyPI, on Linux the session that linux_session.sh starts and on macOS the Accessibility permission.
# More tests on Windows freeze the browser process of WebView2, which uses the folder with the storage of the page, so
# that it ends late.
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

import psutil

from driver.clock import Clock
from driver.control import Control
from driver.driver_error import DriverError
from driver.mouse_button import MouseButton
from driver.role import Role
from driver.synchronizer import wait_until

WINDOWS = "win32"
MAC = "darwin"
UI_SHOWN = "Phase UIShown "
SPLASH_SHOWN = "Phase SplashShown "
PAGE_OPENED = "Phase PageOpened "
APP_ANSWERED = "Phase AppAnswered "
NO_ANSWER = "Palworld Randomizer does not respond."
RESTART = "Restart"
WAIT = "Wait"
OK = "OK"
PAGE_ENDED = "The process of the page ended."
FOLDER_IN_USE = "WebView2 does not leave the folder with the stored settings."

# Why the tests of the folder run on Windows alone.
ONE_FOLDER = "On Linux and macOS running apps share a folder."

# The process that runs a page and, on Windows, its argument, which the other processes of WebView2 lack.
PAGE_PROCESS = {WINDOWS: "msedgewebview2.exe", MAC: "com.apple.WebKit.WebContent"}.get(sys.platform,
    "WebKitWebProcess")
PAGE_ARGUMENT = "--type=renderer"

# The .NET program that a page of the app starts.
PROGRAM = "PalworldRandomizer.AppProcess"

# The start of the argument that the browser process of WebView2 alone lacks.
KIND_ARGUMENT = "--type="

# The argument of a process of WebView2 that names the folder with the storage of its page.
FOLDER_ARGUMENT = "--user-data-dir="

# The environment variable that names the one folder in which WebView2 is looked for, and what the message of Tauri
# without WebView2 says.
WEBVIEW_FOLDER = "WEBVIEW2_BROWSER_EXECUTABLE_FOLDER"
WEBVIEW_NAME = "WebView2 Runtime"
WEBVIEW_ADDRESS = "https://developer.microsoft.com/en-us/microsoft-edge/webview2"

START_SECONDS = 60
WAIT_SECONDS = 10
STOP_SECONDS = 10
# The host waits 10 seconds for the answer of a page that ran, and 60 for the UI of one that starts.
MESSAGE_SECONDS = 25
START_MESSAGE_SECONDS = 75
# Longer than the host waits for the UI.
READ_SECONDS = 65
# A window manager can still move a message that just opened, and a click would miss its button then.
STILL_SECONDS = 0.5
# How long the browser process of an app runs on after the app ended. An app that waits no longer than 3 seconds for the
# folder misses it.
LATE_SECONDS = 10
# The host waits 60 seconds for the folder of its page.
FOLDER_SECONDS = 75
# An app that waits for the folder of a running one takes longer than this to open its page. One slow start of several
# can have another cause.
BESIDE_SECONDS = 3
BESIDE_STARTS = 3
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


# The messages of the app on Windows, which are dialogs of the system.
class WindowsMessages:
    DIALOG_CLASS = "#32770"

    # Reads and answers the messages of the app with the process id.
    def __init__(self, process_id: int, clock: Clock) -> None:
        from windows import win32
        from windows.windows_control_reader import WindowsControlReader
        from windows.windows_input_device import WindowsInputDevice
        win32.use_physical_pixels()
        self._process_id = process_id
        self._reader = WindowsControlReader(self._dialog)
        self.input_device = WindowsInputDevice(clock)

    # The message with its controls. Fails unless the app shows one.
    def read(self) -> Control:
        return self._reader.read_controls()

    # The handle of the one dialog of the app.
    def _dialog(self) -> int:
        from windows import win32
        from windows.shown_windows import shown_windows
        dialogs = [handle for handle in shown_windows({self._process_id})
            if win32.window_class(handle) == self.DIALOG_CLASS]

        if len(dialogs) != 1:
            raise DriverError(f"the app shows {len(dialogs)} messages")

        return dialogs[0]


# The messages of the app on Linux, which are alerts of GTK.
class LinuxMessages:
    # Reads and answers the messages of the app with the process id.
    def __init__(self, process_id: int, clock: Clock) -> None:
        from linux.accessible_frames import AccessibleFrames
        from linux.atspi import Atspi
        from linux.atspi_control_reader import AtspiControlReader
        from linux.x_server import XServer
        from linux.xtest_input_device import XTestInputDevice
        self.process_id = process_id
        self._reader = AtspiControlReader(AccessibleFrames(Atspi.Role.ALERT), self)
        self.input_device = XTestInputDevice(XServer(), clock)

    # The message with its controls. Fails unless the app shows one.
    def read(self) -> Control:
        return self._reader.read_controls()


# The messages of the app on macOS, which the system shows for it as alerts.
class MacMessages:
    # Reads and answers the one alert of the system, which does not tell the process that asked for it.
    def __init__(self, _process_id: int, clock: Clock) -> None:
        from macos.accessibility import Accessibility
        from macos.accessibility_control_reader import AccessibilityControlReader
        from macos.alert_windows import AlertWindows
        from macos.core_foundation import CoreFoundation
        from macos.core_graphics import CoreGraphics
        from macos.quartz_input_device import QuartzInputDevice
        core = CoreFoundation()
        accessibility = Accessibility(core)
        graphics = CoreGraphics(core)
        self._alerts = AlertWindows(accessibility, graphics)
        self._reader = AccessibilityControlReader(accessibility, core, self)
        self.input_device = QuartzInputDevice(graphics, clock)

    # The message with its controls. Fails unless the system shows one.
    def read(self) -> Control:
        return self._reader.read_controls()

    # ControlWindow: the window of the one alert.
    @contextmanager
    def element(self) -> Iterator[int]:
        with self._alerts.elements() as windows:
            if len(windows) != 1:
                raise DriverError(f"macOS shows {len(windows)} alerts")

            yield windows[0]

    # ControlWindow: none, as the tests do not use the keys.
    @contextmanager
    def focused_element(self) -> Iterator[None]:
        yield None


# The error log of the app.
def error_log() -> Path:
    if sys.platform == WINDOWS:
        return Path(os.environ["LOCALAPPDATA"], "Palworld-Randomizer", "error-log.txt")

    if sys.platform == MAC:
        from macos.desktop_app import desktop_error_log
        return desktop_error_log().path

    from linux.linux_target import error_log_path
    return error_log_path()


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


# The browser processes of WebView2 among those that the app started. Each uses the folder with the storage of its page.
def browser_processes(app: psutil.Process) -> list[psutil.Process]:
    return [process for process in app.children(recursive=True) if process.name() == PAGE_PROCESS
        and not any(argument.startswith(KIND_ARGUMENT) for argument in process.cmdline())]


# The running processes, each with its own name. process_iter() of psutil keeps the names of its last list, also when
# those processes ended and Windows gave their numbers to other ones.
def running_processes() -> list[psutil.Process]:
    psutil.process_iter.cache_clear()
    return list(psutil.process_iter())


# The folders with the storage of the running pages on Windows. The storage holds the settings of the UI.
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

    # The names of the running processes by their numbers.
    def names(self) -> dict[int, str]:
        return {process.pid: process.name() for process in running_processes()}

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
        self.executable = Path(os.environ["DESKTOP_APP"]).resolve()
        self.folder = Path(tempfile.mkdtemp(prefix="recovery-"))
        self.outputs: list[Path] = []
        self.log = error_log()
        self.logged_before = self.log.stat().st_size if self.log.exists() else 0
        self.addCleanup(self.stop_all)

    # Ends every process of the app, also of one that the app started in its place, and waits until all are gone.
    def stop_all(self) -> None:
        for number in range(len(self.outputs)):
            print(f"Output of the app:\n{self.written(number)}", flush=True)

        running = [process for process in running_processes() if belongs(process, self.executable)]

        for process in running:
            try:
                process.kill()
            except psutil.NoSuchProcess:
                pass

        _, left = psutil.wait_procs(running, timeout=STOP_SECONDS)
        self.assertEqual([], left)

        if sys.platform == MAC:
            self.close_messages()

    # Closes the messages that the ended apps left open. macOS keeps those, and the next test would read one as the
    # message of its own app.
    def close_messages(self) -> None:
        self.messages = MacMessages(0, self.clock)

        # Clicks the button of a message that stands still, and returns how many buttons it has.
        def close() -> int:
            buttons = [control for control in self.still_controls() if control.name == WAIT]

            for button in buttons:
                self.click(button)

            return len(buttons)

        self.wait_until("close the messages", "no message of an ended app", close, lambda count: count == 0,
            WAIT_SECONDS)

    # Starts the app with its output in a new file, which an app that takes its place goes on with.
    def start(self) -> psutil.Popen:
        self.outputs.append(self.folder / f"output-{len(self.outputs)}.txt")

        with self.outputs[-1].open("wb") as output:
            return psutil.Popen([self.executable], stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)

    # Reads until accept takes the value, and returns it. Counts a read that fails as one of a state to come.
    def wait_until[Value](self, step: str, expected: str, read: Callable[[], Value], accept: Callable[[Value], bool],
        limit_seconds: float) -> Value:
        return wait_until(self.clock, step, expected, read, accept, limit_seconds, lambda: None)

    # The output in the file of this number.
    def written(self, number: int) -> str:
        return self.outputs[number].read_text("utf-8", errors="replace")

    # How often an app wrote to its output that its whole UI shows.
    def shown_times(self) -> int:
        return sum(self.written(number).count(UI_SHOWN) for number in range(len(self.outputs)))

    # Waits until the whole UI of the app and of each one started in its place has shown.
    def wait_for_ui(self, times: int) -> None:
        self.wait_until("show the UI", f"{times} times the line {UI_SHOWN!r}", self.shown_times,
            lambda shown: shown == times, START_SECONDS)

    # Waits until the program that a page started has answered as many times.
    def wait_for_program(self, times: int) -> None:
        self.wait_until("start the program", f"{times} times the line {APP_ANSWERED!r}",
            lambda: self.written(-1).count(APP_ANSWERED), lambda answered: answered == times, START_SECONDS)

    # The controls of the message, none while the app shows no message.
    def controls(self) -> list[Control]:
        try:
            return list(self.messages.read().walk())
        except DriverError:
            return []

    # The controls of the message once it stands still, and none before that.
    def still_controls(self) -> list[Control]:
        before = self.controls()
        self.clock.sleep(STILL_SECONDS)
        after = self.controls()
        return after if after == before else []

    # Waits until the app shows a message that stands still, and returns its texts and its buttons by their names.
    def wait_for_message(self, app: psutil.Popen, limit_seconds: float) -> tuple[str, dict[str, Control]]:
        messages = {WINDOWS: WindowsMessages, MAC: MacMessages}.get(sys.platform, LinuxMessages)
        self.messages = messages(app.pid, self.clock)
        started = self.clock.now()
        found = self.wait_until("show a message", "a message with buttons", self.still_controls,
            lambda controls: any(control.role is Role.BUTTON for control in controls), limit_seconds)
        print(f"The message showed {self.clock.now() - started:.1f} s after the test began to wait for it.", flush=True)
        return " ".join(control.name for control in found), {control.name: control for control in found
            if control.role is Role.BUTTON}

    # Clicks the button of the message.
    def click(self, button: Control) -> None:
        self.messages.input_device.move_pointer(button.bounds.center)
        self.messages.input_device.click(MouseButton.LEFT, 1)

    # What the apps added to the error log.
    def new_errors(self) -> str:
        if not self.log.exists():
            return ""

        with self.log.open("rb") as log:
            log.seek(self.logged_before)
            return log.read().decode("utf-8", errors="replace")

    # Waits until the error log holds a new entry with the text.
    def wait_for_error(self, text: str) -> None:
        self.wait_until("log the error", f"an entry with {text!r}", self.new_errors, lambda added: text in added,
            WAIT_SECONDS)

    # Waits until the app says that it does not respond and logs it, chooses the restart and waits until the app is
    # gone.
    def restart(self, app: psutil.Popen, limit_seconds: float) -> None:
        text, buttons = self.wait_for_message(app, limit_seconds)
        self.assertIn(NO_ANSWER, text)
        self.assertEqual({RESTART, WAIT}, buttons.keys())
        self.wait_for_error(NO_ANSWER)
        self.click(buttons[RESTART])
        self.assertEqual(0, app.wait(WAIT_SECONDS))

    # Waits until the UI has shown as many times, and checks that its page has the storage in the folders.
    def check_storage(self, times: int, folders: set[str]) -> None:
        self.wait_for_ui(times)
        self.assertEqual(folders, page_folders())

    # Restarts the app and checks that the one in its place shows its whole UI, as the time of this number, with the
    # storage of the old page.
    def check_restart(self, app: psutil.Popen, limit_seconds: float, times: int, folders: set[str]) -> None:
        self.restart(app, limit_seconds)
        self.check_storage(times, folders)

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

        self.wait_for_error(PAGE_ENDED)
        self.wait_for_ui(2)
        self.wait_for_program(2)
        after = programs(app)
        self.assertEqual(1, len(after), f"{before} ran for the old page, and {after} run for the new one.")
        self.assertNotEqual(before, after)
        self.clock.sleep(MESSAGE_SECONDS)
        self.assertIsNone(app.poll())
        self.assertNotIn(NO_ANSWER, self.new_errors())

    # An app whose page ended offers a restart, which brings a working page.
    @unittest.skipIf(sys.platform == MAC, "macOS tells the app that its page ended, and the app loads it again.")
    def test_an_ended_page_leads_to_a_restart(self) -> None:
        app = self.start()
        self.wait_for_ui(1)
        pages = page_processes(app)
        folders = page_folders()
        self.assertNotEqual([], pages)

        for page in pages:
            page.kill()

        self.check_restart(app, MESSAGE_SECONDS, 2, folders)

    # An app whose page hangs offers a restart, which brings a working page.
    def test_a_frozen_page_leads_to_a_restart(self) -> None:
        app = self.start()
        self.wait_for_ui(1)
        pages = page_processes(app)
        folders = page_folders()
        self.assertNotEqual([], pages)

        for page in pages:
            page.suspend()

        self.check_restart(app, MESSAGE_SECONDS, 2, folders)

    # An app whose page hangs stays when the user waits, and shows no further message once the page goes on.
    def test_a_page_that_goes_on_stays(self) -> None:
        app = self.start()
        self.wait_for_ui(1)
        pages = page_processes(app)

        for page in pages:
            page.suspend()

        _, buttons = self.wait_for_message(app, MESSAGE_SECONDS)

        for page in pages:
            page.resume()

        self.click(buttons[WAIT])
        self.clock.sleep(MESSAGE_SECONDS)
        self.assertRaises(DriverError, self.messages.read)
        self.assertIsNone(app.poll())
        self.assertEqual(1, self.new_errors().count(NO_ANSWER))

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
            self.wait_until("freeze the page", "a frozen page", lambda: len(frozen), lambda count: count > 0,
                START_SECONDS)
            self.clock.sleep(1)
        finally:
            shown.set()
            freezer.join()

        self.assertEqual(0, self.shown_times())
        self.check_restart(app, START_MESSAGE_SECONDS, 1, page_folders())

    # Starts the app, waits for its UI and freezes its browser process, which then does not end with the app. Returns
    # the app, its browser processes and the folders with the storage of its page.
    def start_with_late_browser(self) -> tuple[psutil.Popen, list[psutil.Process], set[str]]:
        app = self.start()
        self.wait_for_ui(1)
        folders = page_folders()
        browsers = browser_processes(app)
        self.assertNotEqual([], browsers)

        for browser in browsers:
            browser.suspend()

        return app, browsers, folders

    # Lets the browser processes of an app that ended go on after a while, so that they end late.
    def end_late(self, browsers: list[psutil.Process]) -> None:
        self.clock.sleep(LATE_SECONDS)

        for browser in browsers:
            browser.resume()

    # A restarted app finds the storage of its page, also when the browser process of the old one ends late.
    @unittest.skipUnless(sys.platform == WINDOWS, ONE_FOLDER)
    def test_a_restart_waits_for_the_storage(self) -> None:
        app, browsers, folders = self.start_with_late_browser()
        self.restart(app, MESSAGE_SECONDS)
        self.end_late(browsers)
        self.check_storage(2, folders)

    # An app that the user starts right after another one ended finds the storage too.
    @unittest.skipUnless(sys.platform == WINDOWS, ONE_FOLDER)
    def test_a_start_after_an_end_waits_for_the_storage(self) -> None:
        app, browsers, folders = self.start_with_late_browser()
        app.kill()
        app.wait(WAIT_SECONDS)
        self.start()
        self.end_late(browsers)
        self.check_storage(2, folders)

    # An app whose storage stays in use opens without it in the end, and says so in the error log.
    @unittest.skipUnless(sys.platform == WINDOWS, ONE_FOLDER)
    def test_a_start_without_its_storage_says_so(self) -> None:
        app, _, folders = self.start_with_late_browser()
        app.kill()
        app.wait(WAIT_SECONDS)
        self.start()
        self.wait_until("log the error", f"an entry with {FOLDER_IN_USE!r}", self.new_errors,
            lambda added: FOLDER_IN_USE in added, FOLDER_SECONDS)
        self.wait_for_ui(2)
        self.assertEqual(1, len(page_folders() - folders))
        self.assertNotIn(NO_ANSWER, self.new_errors())

    # The seconds from the splash of the app that started last until its page opened.
    def last_opening(self) -> float:
        lines = self.written(-1).splitlines()
        splash, page = (next(int(line.removeprefix(phase)) for line in lines if line.startswith(phase))
            for phase in (SPLASH_SHOWN, PAGE_OPENED))
        return (page - splash) / 1000

    # An app that starts beside a running one takes another folder at once.
    @unittest.skipUnless(sys.platform == WINDOWS, ONE_FOLDER)
    def test_a_start_beside_a_running_app_does_not_wait(self) -> None:
        self.start()
        self.wait_for_ui(1)
        folders = page_folders()
        openings = []

        for number in range(BESIDE_STARTS):
            beside = self.start()
            self.wait_for_ui(number + 2)
            self.assertEqual(1, len(page_folders() - folders))
            openings.append(self.last_opening())
            beside.kill()
            beside.wait(WAIT_SECONDS)

        print(f"The pages opened {openings} s after the splash.", flush=True)
        self.assertLess(min(openings), BESIDE_SECONDS)

    # On Windows without WebView2 the app says what is missing and where to get it. No other message joins this one
    # while the user reads it, and the app ends with it.
    @unittest.skipUnless(sys.platform == WINDOWS, "Linux and macOS bring their web view with the system.")
    def test_a_start_without_webview2_says_what_to_install(self) -> None:
        with (tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {WEBVIEW_FOLDER: empty})):
            app = self.start()
            text, buttons = self.wait_for_message(app, WAIT_SECONDS)
            self.assertIn(WEBVIEW_NAME, text)
            self.assertIn(WEBVIEW_ADDRESS, text)
            self.clock.sleep(READ_SECONDS)
            self.messages.read()
            self.click(buttons[OK])
            self.assertNotEqual(0, app.wait(WAIT_SECONDS))


if __name__ == "__main__":
    unittest.main(verbosity=2)
