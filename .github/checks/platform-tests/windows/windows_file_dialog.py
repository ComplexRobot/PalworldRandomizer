from pathlib import Path

from desktop.file_dialog import FileDialog
from driver.input_device import InputDevice
from driver.key import Key
from driver.step_failure import StepFailure
from driver.window_owner import WindowOwner
from windows import win32
from windows.windows_control_reader import WindowsControlReader
from windows.windows_messages import DIALOG_CLASS


# The dialog of Windows, a window that belongs to the one of the app. The box for the name of the file has the keys at
# first, and the list with the types of files follows it.
class WindowsFileDialog(FileDialog):
    # Finds the dialog among the windows of the app's process.
    def __init__(self, app: WindowOwner, device: InputDevice) -> None:
        super().__init__(WindowsControlReader(self._handle), device)
        self._app = app

    # FileDialog: whether the window of the app has a visible dialog.
    def is_open(self) -> bool:
        return self._handles() != []

    # FileDialog: types the path into the box.
    def choose(self, path: Path) -> None:
        self.actions.type_text(str(path))
        self.actions.press_keys(Key.ENTER)

    # FileDialog: goes to the list, opens it, takes the row after the first one and goes back to the box.
    def show_all_files(self, type_name: str) -> None:
        for keys in ((Key.TAB,), (Key.DOWN,), (Key.DOWN,), (Key.ENTER,), (Key.SHIFT, Key.TAB)):
            self.actions.press_keys(*keys)

    # The window of the dialog. Fails the step when none is open.
    def _handle(self) -> int:
        handles = self._handles()

        if len(handles) != 1:
            raise StepFailure("find the dialog", "one dialog of the app", f"{len(handles)}")

        return handles[0]

    # The windows of the visible dialogs of the process that belong to another window.
    def _handles(self) -> list[int]:
        return [handle for handle in win32.top_level_windows()
            if win32.window_process_id(handle) == self._app.process_id and win32.is_visible(handle)
            and win32.window_class(handle) == DIALOG_CLASS and win32.is_owned(handle)]
