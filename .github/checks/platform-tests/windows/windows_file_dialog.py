from collections.abc import Callable
from pathlib import Path

from desktop.file_dialog import FileDialog
from driver.clock import Clock
from driver.control import Control
from driver.input_device import InputDevice
from driver.key import Key
from driver.role import Role
from driver.step_failure import StepFailure
from windows import win32
from windows.path_box import PathBox
from windows.windows_control_reader import WindowsControlReader
from windows.windows_messages import DIALOG_CLASS

# The name of the box for the name of the file.
NAME_BOX = "File name:"


# The dialog of Windows, a window that belongs to the one of the app. The box for the name of the file has the keys at
# first, and the list with the types of files follows it.
class WindowsFileDialog(FileDialog):
    # Finds the dialog among the windows whose handles belongs takes, and waits on the clock. all_files_key goes from
    # the type with which the dialog opens to all files, which by default come after it in the list.
    def __init__(self, belongs: Callable[[int], bool], device: InputDevice, clock: Clock,
        all_files_key: Key = Key.DOWN) -> None:
        super().__init__(WindowsControlReader(self._handle), device)
        self._belongs = belongs
        self._all_files_key = all_files_key
        self._box = PathBox(self._name_box, self.actions, clock)

    # FileDialog: whether one of the windows is a visible dialog.
    def is_open(self) -> bool:
        return self._handles() != []

    # FileDialog: enters the path in the box.
    def choose(self, path: Path) -> None:
        self._box.enter(path)

    # Waits until no dialog is open after the choice of the file at the path.
    def wait_for_close(self, path: Path) -> None:
        self._box.wait_for_close(path)

    # FileDialog: goes to the list, opens it and takes the row of all files.
    def show_all_files(self, type_name: str) -> None:
        for key in (Key.TAB, Key.DOWN, self._all_files_key, Key.ENTER):
            self.actions.press_keys(key)

    # The box for the name of the file, None while no dialog is open. It is the holder of the box, which has the keys
    # when the box takes them, and whose name is the text in the box. Fails the step when the dialog has no box yet.
    def _name_box(self) -> Control | None:
        if not self.is_open():
            return None

        boxes = [control for control in self.read_controls().walk()
            if any(child.role == Role.COMBO_BOX and child.name == NAME_BOX for child in control.children)]

        if len(boxes) != 1:
            raise StepFailure("find the box for the name", f"one box {NAME_BOX!r}", f"{len(boxes)}")

        return boxes[0]

    # The window of the dialog. Fails the step when none is open.
    def _handle(self) -> int:
        handles = self._handles()

        if len(handles) != 1:
            raise StepFailure("find the dialog", "one dialog of the app", f"{len(handles)}")

        return handles[0]

    # The windows of the visible dialogs that another window owns and belongs takes.
    def _handles(self) -> list[int]:
        return [handle for handle in win32.top_level_windows() if win32.is_visible(handle)
            and win32.window_class(handle) == DIALOG_CLASS and win32.is_owned(handle) and self._belongs(handle)]
