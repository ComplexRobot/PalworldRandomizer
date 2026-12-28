from browsers.profile_processes import ProfileProcesses
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from driver.window_owner import WindowOwner
from linux.accessible_windows import AccessibleWindows
from linux.app_windows import AppWindows


# The one window of a browser that runs in the processes.
class LinuxBrowserWindow(WindowOwner):
    # Looks for it among the windows on the X server and those on the accessibility bus.
    def __init__(self, processes: ProfileProcesses, windows: AppWindows,
        accessible_windows: AccessibleWindows) -> None:
        self._processes = processes
        self._windows = windows
        self._accessible_windows = accessible_windows

    # WindowOwner: the id of the browser's first process, which owns its windows. Fails the step unless the browser
    # shows one window and the accessibility bus lists one for it.
    @property
    def process_id(self) -> int:
        process_id = self._processes.process_id
        windows = self._windows.of_process(process_id)
        listed = self._accessible_windows.has_one(process_id)

        if len(windows) != 1 or not listed:
            raise StepFailure("find the browser's window", "one window that the accessibility bus lists too",
                f"{len(windows)} windows, and {'one' if listed else 'not one'} on the accessibility bus")

        return process_id

    # Asks the window manager to bring the window to the foreground.
    def activate(self) -> None:
        self._windows.restore(self.process_id)

    # Gives the window the bounds, as far as the browser allows a window so small.
    def place(self, bounds: Rectangle) -> None:
        self._windows.place(self.process_id, bounds)
