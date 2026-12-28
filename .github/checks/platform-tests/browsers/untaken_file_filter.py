from collections.abc import Callable

from browsers.file_dialog import FileDialog
from browsers.file_filter import FILTERED_FILES, OTHER_FILE, FileFilter
from desktop.file_dialog import FileDialog as ReadableDialog
from driver.clock import Clock
from driver.limits import DIALOG_SECONDS
from driver.session import Session

# The seconds for which a dialog that refuses a file has to stay open.
HOLD_SECONDS = 1


# The filter of a dialog that lists every file and takes only those which it offers, as that of macOS. It has no switch
# to all files.
class UntakenFileFilter(FileFilter):
    # Reads and steers the dialog through readable and opens it through the dialog.
    def __init__(self, readable: ReadableDialog, dialog: FileDialog, clock: Clock) -> None:
        super().__init__(readable.is_open, readable.cancel, clock)
        self._readable = readable
        self._dialog = dialog

    # FileFilter: picks OTHER_FILE, after which the dialog has to stay open.
    def check(self, session: Session, open_dialog: Callable[[], None]) -> str:
        self._dialog.open(open_dialog)
        session.waits.wait_until("look into the dialog", f"{FILTERED_FILES} in its list", self._readable.names,
            lambda names: names.issuperset(FILTERED_FILES), DIALOG_SECONDS)
        self._readable.pick(OTHER_FILE)
        session.waits.hold(f"pick {OTHER_FILE}, which is no archive", "the dialog open", self._is_open, bool,
            HOLD_SECONDS)
        return f"the dialog lists {', '.join(FILTERED_FILES)}, and does not take {OTHER_FILE}"
