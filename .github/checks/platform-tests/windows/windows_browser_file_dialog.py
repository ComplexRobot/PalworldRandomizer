from pathlib import Path

from browsers.file_dialog import FileDialog
from windows.path_box import PathBox


# The dialog of Windows in which the user of a browser chooses a file.
class WindowsBrowserFileDialog(FileDialog):
    # Takes the box for the name of the file, and the parts of FileDialog.
    def __init__(self, box: PathBox, *parts: object) -> None:
        super().__init__(*parts)
        self._box = box

    # FileDialog: enters the path in the box.
    def _enter(self, file: Path) -> None:
        self._box.enter(file)

    # FileDialog: waits until no dialog is open, and then for the window of the browser, which counts as the one in the
    # foreground also while it has a dialog.
    def _wait_for_close(self, file: Path) -> None:
        self._box.wait_for_close(file)
        super()._wait_for_close(file)
