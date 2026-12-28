import tempfile
from pathlib import Path
from typing import TextIO

from browsers.browser_target import BrowserTarget
from browsers.checked_session import passes
from browsers.file_buttons import CHOOSE
from browsers.file_drops import drop_file
from browsers.game_data_checks import wait_for_text
from browsers.loaded_game_data import ready
from browsers.planted_files import PLANTED_FILES
from browsers.start_limits import LOAD_SECONDS, STEP_SECONDS
from browsers.written_files import write_files
from cases.contrast_marks import FILES_NEEDED, NEW_TAB_NEXT, wait_for_marks
from cases.foreign_drag import ForeignDrag
from driver.clock import Clock
from driver.picture import Color
from driver.session import Session

BUTTONS = tuple(f"{CHOOSE} {name}" for name in PLANTED_FILES.values())


# The check of Setup in one real browser while a contrast theme of the system is on.
class ContrastChecks:
    # Checks the target, whose browser remembers no files at first. Uses the drag, waits on the clock and prints to the
    # output.
    def __init__(self, browser: BrowserTarget, drag: ForeignDrag, clock: Clock, output: TextIO) -> None:
        self._browser = browser
        self._drag = drag
        self._clock = clock
        self._output = output

    # Requires a line in the color that the theme gives what is chosen around both boxes while the app needs the files.
    # Once the game data of good files is loaded, the New tab button alone has such a line. Returns whether the check
    # passed.
    def check_marks(self, highlight: Color) -> bool:
        # Looks at the marks, drops both files and looks again.
        def steps(session: Session) -> str:
            wait_for_marks(session, "start without files", BUTTONS, highlight, FILES_NEEDED, STEP_SECONDS)

            with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
                for file in write_files(folder).values():
                    drop_file(session, self._drag, file, session.read_window().bounds)

                wait_for_text(session, "load the game data", ready(), LOAD_SECONDS)

            wait_for_marks(session, "load the game data", BUTTONS, highlight, NEW_TAB_NEXT, STEP_SECONDS)
            return f"the outlines of both boxes and then the border of the New tab button in the color {highlight}"

        return passes("the marks of Setup show in a contrast theme", self._browser.target, self._clock, self._output,
            steps)
