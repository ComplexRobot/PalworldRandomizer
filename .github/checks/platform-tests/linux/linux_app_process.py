from collections.abc import Callable

from driver.clock import Clock
from driver.error_log import ErrorLog
from driver.launched_desktop_app import START_SECONDS, LaunchedDesktopApp
from driver.launched_process import LaunchedProcess
from driver.synchronizer import wait_until
from linux.app_windows import AppWindows


# The published desktop app on Linux. A start returns once ready takes the app's process id, and fails when the app
# exits first or ready does not take it within START_SECONDS.
class LinuxAppProcess(LaunchedDesktopApp):
    # Runs the process as LaunchedDesktopApp does and finds the app's window among the windows.
    def __init__(self, process: LaunchedProcess, error_log: ErrorLog, clock: Clock, ready: Callable[[int], bool],
        windows: AppWindows) -> None:
        super().__init__(process, error_log, clock)
        self._ready = ready
        self._windows = windows

    # AppProcess: starts the app and waits until it is ready.
    def start(self) -> None:
        self.launch()
        wait_until(self._clock, "start the app", "the app ready", lambda: self._ready(self.process_id), bool,
            START_SECONDS, self._process.require_running)

    # DesktopApp: asks the window manager to minimize the app's window.
    def minimize(self) -> None:
        self._windows.minimize(self.process_id)

    # DesktopApp: asks the window manager to show the app's minimized window again.
    def restore(self) -> None:
        self._windows.restore(self.process_id)
