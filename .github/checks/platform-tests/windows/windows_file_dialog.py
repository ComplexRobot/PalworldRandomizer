from collections.abc import Callable
from functools import partial
from pathlib import Path

from desktop.type_list_dialog import TypeListDialog
from driver.clock import Clock
from driver.control import Control
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.key import Key
from driver.role import Role
from driver.step_failure import StepFailure
from windows.described_windows import key_window_in_words, windows_in_words
from windows.dialog_window import DialogWindow
from windows.path_box import PathBox
from windows.windows_control_reader import WindowsControlReader

# The name of the box for the name of the file.
NAME_BOX = "File name:"


# The dialog of Windows, a window that belongs to the one of the app. The box for the name of the file has the keys at
# first, and the list with the types of files follows it.
class WindowsFileDialog(TypeListDialog):
    # Reads the controls in the window with the reader, enters a path through the box and sends the other keys through
    # the device. all_files_key goes from the type with which the dialog opens to all files.
    def __init__(self, window: DialogWindow, reader: ControlReader, box: PathBox, device: InputDevice,
        all_files_key: Key) -> None:
        super().__init__(reader, device)
        self._window = window
        self._box = box
        self._all_files_key = all_files_key

    # FileDialog: whether one of the windows is a visible dialog.
    def is_open(self) -> bool:
        return self._window.is_open()

    # FileDialog: every window that belongs takes, also a hidden one, which can be a dialog that does not show yet.
    def describe_windows(self) -> str:
        return f"the windows of the app: {windows_in_words(self._window.candidates())}"

    # FileDialog: the window of any program to which the system sends the keys.
    def describe_key_window(self) -> str:
        return f"the window with the keys: {key_window_in_words()}"

    # FileDialog: enters the path in the box.
    def choose(self, path: Path) -> None:
        self._box.enter(path, self.actions)

    # Waits until no dialog is open after the choice of the file at the path.
    def wait_for_close(self, path: Path) -> None:
        self._box.wait_for_close(path)

    # TypeListDialog: goes to the list, opens it and takes the row of all files.
    def show_all_files(self, type_name: str) -> None:
        for key in (Key.TAB, Key.DOWN, self._all_files_key, Key.ENTER):
            self.actions.press_keys(key)


# The box for the name of the file in the window that the reader reads, None while no dialog is open. It is the holder
# of the box, which has the keys when the box takes them, and whose name is the text in the box. Fails the step when the
# dialog has no box yet.
def name_box(window: DialogWindow, reader: ControlReader) -> Control | None:
    if not window.is_open():
        return None

    boxes = [control for control in reader.read_controls().walk()
        if any(child.role == Role.COMBO_BOX and child.name == NAME_BOX for child in control.children)]

    if len(boxes) != 1:
        raise StepFailure("find the box for the name", f"one box {NAME_BOX!r}", f"{len(boxes)}")

    return boxes[0]


# The dialog among the windows whose handles belongs takes. Sends the input through the device and waits on the clock.
# all_files_key is that of WindowsFileDialog. By default, all files come after the first type in the list.
def windows_file_dialog(belongs: Callable[[int], bool], device: InputDevice, clock: Clock,
    all_files_key: Key = Key.DOWN) -> WindowsFileDialog:
    window = DialogWindow(belongs)
    reader = WindowsControlReader(window.handle)
    box = PathBox(partial(name_box, window, reader), clock)
    return WindowsFileDialog(window, reader, box, device, all_files_key)
