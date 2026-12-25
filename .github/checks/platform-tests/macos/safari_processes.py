from collections.abc import Callable, Mapping
from pathlib import Path

import psutil

from browsers.browser_processes import BrowserProcesses
from driver.clock import Clock
from driver.commands import run_command
from driver.driver_error import DriverError
from driver.processes import end_processes
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until
from macos.accessibility import VALUE_SIZE, Accessibility, Element
from macos.accessibility_attributes import CLOSE_BUTTON, SIZE, WINDOWS
from macos.text_checks import TEXT_CHECKS_OFF

# The end of the path of Safari's executable, which macOS runs from a volume of its own.
EXECUTABLE_END = "/Safari.app/Contents/MacOS/Safari"

# The settings that "Block all cookies" in Safari's settings writes, as arguments for one start.
STORAGE_BLOCKED = ("-BlockStoragePolicy", "0", "-WebKitStorageBlockingPolicy", "2",
    "-WebKitPreferences.storageBlockingPolicy", "2")

# The size that the later windows of Safari take over from its first one. A window as wide as the screen would make
# MacWindowReader ask a new process for the area of the screen at each read.
WINDOW_SIZE = (1000, 640)

# The first start on a new Mac takes 30 seconds.
START_LIMIT_SECONDS = 120
OPEN_LIMIT_SECONDS = 60
CLOSE_LIMIT_SECONDS = 5


# The one Safari of the user, which macOS starts and which has no profile to choose. The first start launches it anew,
# and a stop closes its windows alone, because a new launch takes longer than a case. Each start of the app has an
# address with a port of its own, so that it finds no data of an earlier one.
class SafariProcesses(BrowserProcesses):
    # Runs the application with the settings, finds its windows through the accessibility calls and waits on the clock.
    def __init__(self, application: Path, settings: tuple[str, ...], accessibility: Accessibility,
        clock: Clock) -> None:
        self._application = application
        self._settings = settings
        self._accessibility = accessibility
        self._clock = clock
        self._process: psutil.Process | None = None

    # BrowserProcesses: opens the addresses as the tabs of one new window. Safari selects the last one.
    def start(self, *addresses: str) -> None:
        if not self.is_running():
            self._launch()

        self._open(*addresses)

    # WindowOwner: the id of the process with the windows.
    @property
    def process_id(self) -> int:
        if self._process is None:
            raise DriverError("Safari has not been started")

        return self._process.pid

    # RunningOwner: whether Safari still runs, without its exit code, which only macOS gets.
    def require_running(self) -> None:
        if not self.is_running():
            raise DriverError("Safari does not run")

    # BrowserProcesses: whether the Safari that start launched still runs.
    def is_running(self) -> bool:
        return self._process is not None and self._process.is_running()

    # BrowserProcesses: Safari writes no output, so only whether it runs.
    def logs(self) -> Mapping[str, str]:
        return {"Safari": "running" if self.is_running() else "not running"}

    # BrowserProcesses: closes every window. Ends Safari when one stays, so that the next start launches it anew.
    def stop(self) -> None:
        if not self.is_running():
            return

        try:
            self._close_windows()
        except StepFailure as failure:
            print(f"::warning::{failure}", flush=True)
            end_safari()

    # Launches Safari without a window, and once more when a window of the first launch stays open.
    def _launch(self) -> None:
        started = self._clock.now()

        try:
            self._launch_once()
        except StepFailure as failure:
            print(f"::warning::{failure}. Launching Safari once more.", flush=True)
            self._launch_once()

        print(f"Safari started in {self._clock.now() - started:.1f} s.", flush=True)

    # Ends a Safari that runs, launches a new one, gives its first window WINDOW_SIZE and closes it.
    def _launch_once(self) -> None:
        end_safari()
        self._open("--args", *TEXT_CHECKS_OFF, *self._settings)
        self._process = wait_until(self._clock, "start Safari", "a process of Safari", _safari,
            lambda process: process is not None, START_LIMIT_SECONDS)
        wait_until(self._clock, "start Safari", "a window of Safari", lambda: self._for_each_window(self._resize),
            lambda count: count > 0, START_LIMIT_SECONDS)
        self._close_windows()

    # Hands the arguments to Safari through the command open, which starts it when it does not run. The command also
    # fails or hangs when Safari takes long to answer, and the wait for the windows then decides.
    def _open(self, *arguments: str) -> None:
        try:
            run_command(["open", "-F", "-a", self._application, *arguments], OPEN_LIMIT_SECONDS)
        except DriverError as failure:
            print(f"::warning::{failure}", flush=True)

    # Closes the windows until none is left. Fails the step when one stays for CLOSE_LIMIT_SECONDS.
    def _close_windows(self) -> None:
        wait_until(self._clock, "close the windows of Safari", "no window",
            lambda: self._for_each_window(self._press_close), lambda count: count == 0, CLOSE_LIMIT_SECONDS)

    # Does the action with each window and returns their number. Fails the step when Safari gives no answer.
    def _for_each_window(self, act: Callable[[Element], None]) -> int:
        try:
            with (self._accessibility.application(self.process_id) as application,
                self._accessibility.attributes(application, (WINDOWS,)) as values):
                windows = (values or {}).get(WINDOWS)

                if not isinstance(windows, list):
                    raise StepFailure("list the windows of Safari", "a list", repr(windows))

                for window in windows:
                    act(window)

                return len(windows)
        except DriverError as failure:
            raise StepFailure("reach the windows of Safari", "an answer", str(failure)) from failure

    # Gives the window WINDOW_SIZE. A window that refuses it keeps its size, with which the reads take longer.
    def _resize(self, window: Element) -> None:
        try:
            self._accessibility.set_numbers(window, SIZE, VALUE_SIZE, WINDOW_SIZE)
        except DriverError as failure:
            print(f"The window of Safari keeps its size: {failure}", flush=True)

    # Presses the close button of the window, if it has one.
    def _press_close(self, window: Element) -> None:
        with self._accessibility.attributes(window, (CLOSE_BUTTON,)) as values:
            button = (values or {}).get(CLOSE_BUTTON)

            if isinstance(button, int):
                self._accessibility.press(button)


# Ends the running Safari, if any. Fails when it still runs after CLOSE_LIMIT_SECONDS.
def end_safari() -> None:
    process = _safari()

    if process is not None and end_processes([process], CLOSE_LIMIT_SECONDS):
        raise DriverError(f"Safari still ran {CLOSE_LIMIT_SECONDS} seconds after its end")


# The process of the running Safari, None without one.
def _safari() -> psutil.Process | None:
    return next((process for process in psutil.process_iter(["exe"])
        if (process.info["exe"] or "").endswith(EXECUTABLE_END)), None)
