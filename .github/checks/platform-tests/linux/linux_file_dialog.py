from dataclasses import replace
from pathlib import Path

from desktop.file_dialog import FileDialog
from desktop.limits import WAIT_SECONDS
from driver.clock import Clock
from driver.control import Control
from driver.input_device import InputDevice
from driver.key import Key
from driver.synchronizer import wait_until
from driver.window_owner import WindowOwner
from driver.window_state import WindowState
from linux.accessible_windows import AccessibleWindows
from linux.app_windows import AppWindows
from linux.atspi import Atspi
from linux.atspi_control_reader import AtspiControlReader
from linux.x_server import XServer

# The property that names the window to which a dialog belongs, and the one that names the window with the keys.
OWNER = "WM_TRANSIENT_FOR"
ACTIVE_WINDOW = "_NET_ACTIVE_WINDOW"


# The dialog of GTK, a window of its own beside the one of the app. Its list of files has the keys at first, and a slash
# typed there opens a box for a path.
class LinuxFileDialog(FileDialog):
    # Finds the dialog among the windows of the app's process, and waits on the clock.
    def __init__(self, server: XServer, app: WindowOwner, device: InputDevice, clock: Clock) -> None:
        self._server = server
        self._clock = clock
        self._windows = AccessibleWindows(Atspi.Role.FILE_CHOOSER)
        self._app = app
        self._lists = AccessibleWindows(Atspi.Role.WINDOW)
        self._list_reader = AtspiControlReader(self._lists, app)
        super().__init__(AtspiControlReader(self._windows, app), device)

    # FileDialog: whether the process has a dialog on the accessibility bus, and one of its windows belongs to another.
    def is_open(self) -> bool:
        return self._owned_windows() != [] and self._windows.of_process(self._app.process_id) != []

    # WindowReader: the dialog, which has the keys when the window manager gives them to it. The open list of the types
    # is a window of its own then, so no control of the dialog has them.
    def read_window(self) -> WindowState:
        active = self._server.values(ACTIVE_WINDOW)
        return replace(super().read_window(), foreground=any(window in active for window in self._owned_windows()))

    # The windows of the process that belong to another one of it.
    def _owned_windows(self) -> list[int]:
        windows = AppWindows(self._server).of_process(self._app.process_id)
        return [window for window in windows
            if any(owner in windows for owner in self._server.values_unless_gone(OWNER, window) or ())]

    # FileDialog: types the slash that opens the box, then the rest of the path, and presses Enter once the box holds
    # the whole path.
    def choose(self, path: Path) -> None:
        typed = str(path)
        self._type_in_box(typed[:1], typed[:1])
        self._type_in_box(typed[1:], typed)
        self.actions.press_keys(Key.ENTER)

    # Types the text, and waits until the box for the path has the keys and holds what is expected. The box has no name,
    # so the reader names it by its text.
    def _type_in_box(self, text: str, expected: str) -> None:
        self.actions.type_text(text)
        wait_until(self._clock, f"type {text!r} in the dialog", f"the box with the keys and {expected!r}",
            lambda: [control.name for control in self.read_controls().walk() if control.focused],
            lambda names: expected in names, WAIT_SECONDS)

    # FileDialog: opens the list of the types, which has the name of the present one, and clicks the row below that one.
    # GTK loses a key that comes before the list is open.
    def show_all_files(self, type_name: str) -> None:
        types = next(control for control in self.read_controls().walk() if control.name == type_name)
        self.actions.click(types.bounds.center)
        rows = wait_until(self._clock, "open the list of the types", f"a row below {type_name!r}", self._rows,
            lambda rows: len(rows) > 1 and rows[0].name == type_name, WAIT_SECONDS)
        self.actions.click(rows[1].bounds.center)

    # The rows of the open list of the types, from the top, and none while it is closed. The list is a window of its
    # own, which has no name.
    def _rows(self) -> list[Control]:
        if not self._lists.of_process(self._app.process_id):
            return []

        return [control for control in self._list_reader.read_controls().walk() if control.name]
