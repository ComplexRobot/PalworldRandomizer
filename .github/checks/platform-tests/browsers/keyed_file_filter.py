from collections.abc import Callable, Sequence

from browsers.file_dialog import READY_SECONDS, FileDialog
from browsers.file_filter import ARCHIVE, FILTERED_FILES, FIRST_FILE, OTHER_FILE, FileFilter, wait_for_choice
from cases.shortcut import Chord, chord_text
from driver.clock import Clock
from driver.key import Key
from driver.session import Session

# The seconds in which the dialog follows a key.
KEY_SECONDS = 1

# The keys that take the third file of the list, or the last one of a shorter list. The dialog opens with the first one
# selected.
TAKE_THIRD = ((Key.DOWN,), (Key.DOWN,), (Key.ENTER,))


# The filter of a dialog of GTK, by the file that the same keys take. The driver reads no names here, because Chrome
# keeps its dialogs off the accessibility bus. With the filter, the list holds FIRST_FILE and ARCHIVE, and the keys take
# ARCHIVE. Without it, FIRST_FILE and MAPPINGS come first, and the keys take OTHER_FILE.
class KeyedFileFilter(FileFilter):
    # Steers the dialog, whose list of types goes from the first type to all files with all_files_key.
    def __init__(self, dialog: FileDialog, clock: Clock, all_files_key: Key = Key.DOWN) -> None:
        super().__init__(lambda: not dialog.is_alone(), lambda: dialog.press(Key.ESCAPE), clock)
        self._dialog = dialog
        # Goes from the list of the files to that of the types, changes the type and goes back.
        self._switch = ((Key.TAB,), (all_files_key,), (Key.SHIFT, Key.TAB))

    # FileFilter: takes a file with the keys, and once more after the switch.
    def check(self, session: Session, open_dialog: Callable[[], None]) -> str:
        self._take(session, open_dialog, TAKE_THIRD, ARCHIVE)
        self._take(session, open_dialog, (*self._switch, *TAKE_THIRD), OTHER_FILE)
        return (f"the keys take {ARCHIVE}, and after the switch to all files {OTHER_FILE}, the third of "
            f"{', '.join((FIRST_FILE, *FILTERED_FILES))}")

    # Opens the dialog, presses the keys in it and requires them to take the file.
    def _take(self, session: Session, open_dialog: Callable[[], None], keys: Sequence[Chord], file: str) -> None:
        self._dialog.open(open_dialog)
        self._clock.sleep(READY_SECONDS)

        for chord in keys:
            self._dialog.press(*chord)
            self._clock.sleep(KEY_SECONDS)

        step = f"take {file} with the keys {', '.join(map(chord_text, keys))}"
        self._dialog.wait_until_alone(step)
        wait_for_choice(session, step, file)
