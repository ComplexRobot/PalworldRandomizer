import ctypes
import os
import subprocess
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path

from driver.app_process import AppProcess
from driver.clock import Clock
from driver.driver_error import DriverError
from windows import win32

APP_DATA_FOLDER = "Palworld-Randomizer"
ERROR_LOG_NAME = "error-log.txt"
ENTRY_SEPARATOR = "\n\n\n"
OUTPUT_NAME = "app"
WINDOW_LIMIT_SECONDS = 60
FOREGROUND_LIMIT_SECONDS = 5
STOP_LIMIT_SECONDS = 10
POLL_SECONDS = 0.1


# The published desktop app as one process. Its start returns once the app's window is shown and in the foreground.
# Its uncaught errors are the entries it adds to error-log.txt in its app data folder, and its output is what it
# writes to standard output and standard error.
class WindowsAppProcess(AppProcess):
    # Runs the executable and waits with the clock.
    def __init__(self, executable: Path, clock: Clock) -> None:
        self._executable = executable
        self._clock = clock
        self._error_log = Path(os.environ["LOCALAPPDATA"], APP_DATA_FOLDER, ERROR_LOG_NAME)
        self._output = Path(tempfile.mkdtemp(prefix="windows-app-"), "output.txt")
        self._process: subprocess.Popen[bytes] | None = None
        self._logged_before = 0

    # Starts the executable, waits up to 60 seconds for its window and brings the window to the foreground. Fails
    # when the executable cannot start, exits first or shows no window in time.
    def start(self) -> None:
        self._logged_before = self._error_log.stat().st_size if self._error_log.exists() else 0

        try:
            with self._output.open("wb") as output:
                self._process = subprocess.Popen([self._executable], stdin=subprocess.DEVNULL, stdout=output,
                    stderr=subprocess.STDOUT)
        except OSError as error:
            raise DriverError(f"the system could not start {self._executable}: {error}") from error

        handle = self._wait_for("show a window", self._shown_window, WINDOW_LIMIT_SECONDS)

        if win32.foreground_window() != handle:
            win32.request_foreground(handle)

        if "CLICK_TO_FOREGROUND" in os.environ and win32.foreground_window() != handle:
            bounds = win32.frame_bounds(handle)
            user32 = ctypes.windll.user32
            user32.SetCursorPos(bounds.left + bounds.width // 2, bounds.top + 8)
            user32.mouse_event(2, 0, 0, 0, 0)
            user32.mouse_event(4, 0, 0, 0, 0)

        self._wait_for("come to the foreground", lambda: win32.foreground_window() == handle,
            FOREGROUND_LIMIT_SECONDS)

    # The error log the app adds its uncaught errors to.
    @property
    def error_log(self) -> Path:
        return self._error_log

    # Whether the process runs.
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    # The entries the app added to its error log since its start.
    def new_errors(self) -> tuple[str, ...]:
        if not self._error_log.exists():
            return ()

        try:
            with self._error_log.open("rb") as log:
                log.seek(self._logged_before)
                added = log.read().decode("utf-8", errors="replace")
        except OSError as error:
            raise DriverError(f"the error log {self._error_log} could not be read: {error}") from error

        return tuple(entry.strip() for entry in added.split(ENTRY_SEPARATOR) if entry.strip())

    # What the app wrote to standard output and standard error.
    def logs(self) -> Mapping[str, str]:
        try:
            return {OUTPUT_NAME: self._output.read_text(encoding="utf-8", errors="replace")}
        except OSError as error:
            raise DriverError(f"the output {self._output} could not be read: {error}") from error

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

    # The handle of the one visible window of the process that no other window owns, None when it shows none. Passes
    # over a tool window, in which a host takes the messages of its threads. Fails when the process does not run or
    # shows several such windows.
    def _shown_window(self) -> int | None:
        if self._process is None or not self.is_running():
            raise DriverError(f"{self._executable} does not run")

        handles = [handle for handle in win32.top_level_windows() if win32.window_process_id(handle) ==
            self._process.pid and win32.is_visible(handle) and not win32.is_owned(handle)
            and not win32.is_tool_window(handle)]

        if len(handles) > 1:
            titles = ", ".join(repr(win32.window_title(handle)) for handle in handles)
            raise DriverError(f"{self._executable} shows {len(handles)} windows: {titles}")

        return handles[0] if handles else None

    # Reads until read returns a true value and returns it. Fails once the process exited, naming its exit code, or
    # once limit_seconds of real time passed.
    def _wait_for[Value](self, expected: str, read: Callable[[], Value | None], limit_seconds: float) -> Value:
        deadline = self._clock.now() + limit_seconds

        while True:
            if self._process is None or self._process.poll() is not None:
                code = None if self._process is None else self._process.returncode
                raise DriverError(f"{self._executable} exited with code {code} before it did {expected}")

            value = read()

            if value:
                return value

            if self._clock.now() >= deadline:
                raise DriverError(f"{self._executable} did not {expected} within {limit_seconds} seconds; "
                    f"the foreground has {win32.describe(win32.foreground_window())}")

            self._clock.sleep(POLL_SECONDS)
