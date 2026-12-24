from browsers.profile_processes import ProfileProcesses
from driver.step_failure import StepFailure
from linux.accessible_frames import AccessibleFrames
from linux.app_windows import AppWindows
from linux.window_owner import WindowOwner


# The one window of a browser that runs in the processes.
class LinuxBrowserWindow(WindowOwner):
    # Looks for it among the windows on the X server and the frames on the accessibility bus.
    def __init__(self, processes: ProfileProcesses, windows: AppWindows, frames: AccessibleFrames) -> None:
        self._processes = processes
        self._windows = windows
        self._frames = frames

    # WindowOwner: the id of the browser's first process, which owns its windows. Fails the step unless the browser
    # shows one window and the accessibility bus lists one frame for it.
    @property
    def process_id(self) -> int:
        process_id = self._processes.process_id
        windows = self._windows.of_process(process_id)
        listed = self._frames.has_one(process_id)

        if len(windows) != 1 or not listed:
            raise StepFailure("find the browser's window", "one window with one frame on the accessibility bus",
                f"{len(windows)} windows, {'one frame' if listed else 'not one frame'}")

        return process_id

    # Asks the window manager to bring the window to the foreground.
    def activate(self) -> None:
        self._windows.restore(self.process_id)
