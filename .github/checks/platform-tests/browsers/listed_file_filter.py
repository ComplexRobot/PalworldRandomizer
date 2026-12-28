from collections.abc import Callable, Collection

from browsers.file_dialog import FileDialog
from browsers.file_filter import ARCHIVE, FILTERED_FILES, FileFilter
from desktop.file_dialog import FileDialog as ReadableDialog
from driver.clock import Clock
from driver.limits import DIALOG_SECONDS
from driver.session import Session

# The seconds for which the files have to stay the same, because a dialog can list its files one after the other.
HOLD_SECONDS = 1

# In place of the name of the type, which each browser words in its own way. The dialog of Windows finds its list of
# types without it.
NO_TYPE_NAME = ""


# The filter of a dialog that lists only the files which it offers, as that of Windows, whose names the driver reads.
class ListedFileFilter(FileFilter):
    # Reads and steers the dialog through readable and opens it through the dialog.
    def __init__(self, readable: ReadableDialog, dialog: FileDialog, clock: Clock) -> None:
        super().__init__(readable.is_open, readable.cancel, clock)
        self._readable = readable
        self._dialog = dialog

    # FileFilter: compares the names before and after the switch.
    def check(self, session: Session, open_dialog: Callable[[], None]) -> str:
        self._dialog.open(open_dialog)
        self._require(session, "look at the files for the archive", (ARCHIVE,))
        self._readable.show_all_files(NO_TYPE_NAME)
        self._require(session, "switch the dialog to all files", FILTERED_FILES)
        return f"the dialog lists {ARCHIVE}, and after the switch to all files {', '.join(FILTERED_FILES)}"

    # Waits until the dialog lists the files alone among FILTERED_FILES, and requires that to stay so.
    def _require(self, session: Session, step: str, files: Collection[str]) -> None:
        expected = sorted(files)
        words = f"{expected} alone of {sorted(FILTERED_FILES)} in the dialog"
        session.waits.wait_until(step, words, self._listed, lambda listed: listed == expected, DIALOG_SECONDS)
        session.waits.hold(step, words, self._listed, lambda listed: listed == expected, HOLD_SECONDS)

    # The names of FILTERED_FILES that the dialog lists.
    def _listed(self) -> list[str]:
        return sorted(self._readable.names().intersection(FILTERED_FILES))
