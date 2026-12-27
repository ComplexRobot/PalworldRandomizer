from collections.abc import Callable
from pathlib import Path

from browsers.file_dialog import FileDialog


# The dialog of Windows in which the user of a browser chooses a file.
class WindowsBrowserFileDialog(FileDialog):
    # Enters the path in the dialog with enter_path, learns with wait_until_none that no dialog is open after the choice
    # of the file at a path, and takes the parts of FileDialog.
    def __init__(self, enter_path: Callable[[Path], None], wait_until_none: Callable[[Path], None],
        *parts: object) -> None:
        super().__init__(*parts)
        self._enter_path = enter_path
        self._wait_until_none = wait_until_none

    # FileDialog: enters the path in the box.
    def _enter(self, file: Path) -> None:
        self._enter_path(file)

    # FileDialog: waits until no dialog is open, and then for the window of the browser, which counts as the one in the
    # foreground also while it has a dialog.
    def _wait_for_close(self, file: Path) -> None:
        self._wait_until_none(file)
        super()._wait_for_close(file)
