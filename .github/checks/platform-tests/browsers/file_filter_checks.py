import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from browsers.browser_target import BrowserTarget
from browsers.checked_session import passes
from browsers.file_buttons import find_button
from browsers.file_dialog import FileDialog
from browsers.file_filter import ARCHIVE, FIRST_FILE, OTHER_FILE, wait_for_choice
from browsers.written_files import write_files
from desktop.setup_texts import CHOOSE
from driver.clock import Clock
from driver.session import Session
from text_files import ENCODING


# The check of the files that the dialog of one real browser offers for a game file.
class FileFilterChecks:
    # Checks the target, whose browser remembers no files at first. Opens the dialog, waits on the clock and prints to
    # the output.
    def __init__(self, browser: BrowserTarget, dialog: FileDialog, clock: Clock, output: TextIO) -> None:
        self._browser = browser
        self._dialog = dialog
        self._filter = browser.driver.file_filter(dialog, clock)
        self._clock = clock
        self._output = output

    # Requires the dialog for the archive to offer it, but neither the mapping file nor a file of no known type beside
    # it. The end of the session closes a dialog that is still open. Returns whether the check passed.
    def check_archive_dialog(self) -> bool:
        # Writes the files, chooses the first one and looks at the next dialog.
        def steps(session: Session) -> str:
            folder = tempfile.TemporaryDirectory(dir=Path.home(), ignore_cleanup_errors=True)
            session.defer(folder.cleanup)
            session.defer(self._filter.close)
            archive = write_files(folder.name)[ARCHIVE]
            archive.with_name(OTHER_FILE).write_text(OTHER_FILE, ENCODING)
            first = archive.with_name(FIRST_FILE)
            first.write_bytes(archive.read_bytes())
            self._dialog.choose(first, _click(session))
            wait_for_choice(session, "choose the first archive", FIRST_FILE)
            return self._filter.check(session, _click(session))

        return passes("the file dialog offers only archives for the archive", self._browser.target, self._clock,
            self._output, steps)


# A function that clicks the button of the archive, where that is at the time of the call.
def _click(session: Session) -> Callable[[], None]:
    return lambda: session.actions.click(find_button(session, f"{CHOOSE} {ARCHIVE}").bounds.center)
