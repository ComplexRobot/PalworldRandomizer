import subprocess
import tempfile
from collections.abc import Mapping
from pathlib import Path

from driver.clock import Clock
from driver.desktop_app import DesktopApp
from driver.driver_error import DriverError
from driver.error_log import ErrorLog
from driver.input_device import InputDevice
from driver.mouse_button import MouseButton
from driver.synchronizer import wait_until
from windows import win32
from windows.shown_windows import shown_windows, window_titles
from windows.taskbar import taskbar_button

OUTPUT_NAME = "app"
# The class of the window in which Tao, the window library of the desktop host, takes the messages of its threads. The
# system counts it as visible, but it is transparent and off the taskbar.
MESSAGE_WINDOW_CLASS = "Tao Thread Event Target"
WINDOW_LIMIT_SECONDS = 60
FOREGROUND_LIMIT_SECONDS = 5
STOP_LIMIT_SECONDS = 10

# The show commands of Windows that minimize a window, by itself and from a shortcut set to "Run: Minimized".
MINIMIZE = 6
SHORTCUT_MINIMIZED = 7


# The published desktop app as one process. Its start returns once the app's window is shown and in the foreground.
# Its uncaught errors are the entries it adds to its error log, and its output is what it writes to standard output and
# standard error.
class WindowsAppProcess(DesktopApp):
    # Runs the executable, reads the error log, clicks the app in the taskbar with the device and waits with the clock.
    def __init__(self, executable: Path, error_log: ErrorLog, device: InputDevice, clock: Clock) -> None:
        self._executable = executable
        self._error_log = error_log
        self._device = device
        self._clock = clock
        self._output = Path(tempfile.mkdtemp(prefix="windows-app-"), "output.txt")
        self._process: subprocess.Popen[bytes] | None = None

    # Starts the executable without waiting for its window. Fails when it cannot start.
    def launch(self) -> None:
        self._launch(None)

    # Starts the executable as a shortcut set to "Run: Minimized" does, without waiting for its window.
    def launch_minimized(self) -> None:
        self._launch(subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW, wShowWindow=SHORTCUT_MINIMIZED))

    # Launches the executable, waits for its window and brings the window to the foreground. Fails when the executable
    # cannot start, exits first or shows no window in time.
    def start(self) -> None:
        self.launch()
        handle = wait_until(self._clock, "start the app", "a window", self._shown_window,
            lambda shown: shown is not None, WINDOW_LIMIT_SECONDS)

        if win32.foreground_window() != handle:
            win32.request_foreground(handle)

        wait_until(self._clock, "bring the window to the foreground", f"window {handle} in the foreground",
            win32.foreground_window, lambda foreground: foreground == handle, FOREGROUND_LIMIT_SECONDS,
            self._require_running)

    # Whether the process runs.
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    # The entries the app added to its error log since its start.
    def new_errors(self) -> tuple[str, ...]:
        return self._error_log.new_entries()

    # What the app wrote to standard output and standard error.
    def logs(self) -> Mapping[str, str]:
        try:
            return {OUTPUT_NAME: self._output.read_text(encoding="utf-8", errors="replace")}
        except OSError as error:
            raise DriverError(f"the output {self._output} could not be read: {error}") from error

    # Asks Windows to minimize the app's window.
    def minimize(self) -> None:
        win32.show_window(self.window_handle(), MINIMIZE)

    # Clicks the app's button in the taskbar, which shows its minimized window in front of the other windows.
    def restore(self) -> None:
        self._device.move_pointer(taskbar_button(win32.window_title(self.window_handle())).bounds.center)
        self._device.click(MouseButton.LEFT, 1)

    # Ends the process and waits for its exit.
    def stop(self) -> None:
        process = self._process

        if process is None or process.poll() is not None:
            return

        process.kill()

        try:
            process.wait(STOP_LIMIT_SECONDS)
        except subprocess.TimeoutExpired as error:
            raise DriverError(f"{self._executable} still ran {STOP_LIMIT_SECONDS} seconds after it was ended") \
                from error

    # The handle of the app's window. Fails when the app does not run or shows not exactly one window.
    def window_handle(self) -> int:
        handle = self._shown_window()

        if handle is None:
            raise DriverError(f"{self._executable} shows no window")

        return handle

    # Starts the executable, with how the system shows its window, if a shortcut says so.
    def _launch(self, startup: "subprocess.STARTUPINFO | None") -> None:
        self._error_log.mark()

        try:
            with self._output.open("wb") as output:
                self._process = subprocess.Popen([self._executable], stdin=subprocess.DEVNULL, stdout=output,
                    stderr=subprocess.STDOUT, startupinfo=startup)
        except OSError as error:
            raise DriverError(f"the system could not start {self._executable}: {error}") from error

    # The handle of the one visible window of the process that no other window owns, None when it shows none. Passes
    # over the message window of Tao. Fails when the process does not run or shows several such windows.
    def _shown_window(self) -> int | None:
        self._require_running()
        handles = [handle for handle in shown_windows({self._process.pid})
            if win32.window_class(handle) != MESSAGE_WINDOW_CLASS]

        if len(handles) > 1:
            raise DriverError(f"{self._executable} shows {len(handles)} windows: {window_titles(handles)}")

        return handles[0] if handles else None

    # Fails when the process does not run, naming its exit code once it exited.
    def _require_running(self) -> None:
        if not self.is_running():
            code = "no code" if self._process is None else self._process.returncode
            raise DriverError(f"{self._executable} does not run: it exited with {code}")
