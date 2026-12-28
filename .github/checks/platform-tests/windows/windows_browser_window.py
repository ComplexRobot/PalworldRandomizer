from browsers.profile_processes import ProfileProcesses
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from windows import win32
from windows.shown_windows import shown_windows, window_titles


# The one window of a browser that runs in the processes.
class WindowsBrowserWindow:
    # Looks among the windows of the processes.
    def __init__(self, processes: ProfileProcesses) -> None:
        self._processes = processes

    # The handles of every window that the browser shows. The open list of types in a file dialog of Firefox is one too.
    def handles(self) -> list[int]:
        return shown_windows(self._processes.ids())

    # The window's handle. Fails the step when the browser shows no window or several.
    def handle(self) -> int:
        handles = self.handles()

        if len(handles) != 1:
            raise StepFailure("find the browser's window", "one window",
                f"{len(handles)} windows {window_titles(handles)}".strip())

        return handles[0]

    # Asks the system to bring the window to the foreground.
    def activate(self) -> None:
        win32.request_foreground(self.handle())

    # Gives the window the bounds, as far as the browser allows a window so small.
    def place(self, bounds: Rectangle) -> None:
        win32.place_window(self.handle(), bounds)
