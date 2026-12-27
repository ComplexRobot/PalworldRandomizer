import tempfile
from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path
from typing import NamedTuple, TextIO

from browsers.browser_target import BrowserTarget
from browsers.checked_session import passes
from browsers.file_dialog import FileDialog
from browsers.loaded_game_data import ICON_NAMES, ready
from browsers.planted_files import PLANTED_CONTENTS, PLANTED_FILES
from browsers.report_kind import ReportKind
from browsers.start_limits import DOTNET_SECONDS
from cases.category_cases import SETUP
from cases.geometry import bottom
from cases.locators import Locators
from cases.new_tab_page import SETTINGS_PAGE
from driver.clock import Clock
from driver.control import Control
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.session import Session
from driver.step_failure import StepFailure
from made_up_game_files import made_up_archive

ARCHIVE = PLANTED_FILES["Archive"]

# How the name of the button starts that opens the dialog for a file, before the name of the file.
CHOOSE = "Choose file"

# The button that tests the files again, the title of the toast about files that passed, and the warning about an
# archive that changed in a browser that does not keep it.
TEST_AGAIN = "Test again"
PASSED_TITLE = "The game files work"
CHANGED = f"{ARCHIVE} has changed since you chose it. Choose the file again now."

# The game version of the archive that replaces the first one. It is longer than that of the first, so that the archive
# has another end, as one of the game has after an update. A made-up archive holds no checksum there.
CHANGED_VERSION = "1.2.4.15"

# How far above the end of the page a button has to end, because a bar of the app covers what is lower.
EDGE = 40

# How often the page may scroll on the way to a button. The limit only ends a hang.
MOST_SCROLLS = 100

# The seconds for Setup to show the button of a file and for the page to tell its icons, and those for Setup to say that
# the game data is loaded, which can begin with the start of .NET. The limits only end a hang.
STEP_SECONDS = 20
LOAD_SECONDS = DOTNET_SECONDS + 60


# The places of one look at Setup: the part of the page that shows, the button of the category Setup and the button to
# which the page scrolls.
class _Look(NamedTuple):
    shown: Rectangle
    category: Rectangle
    button: Rectangle


# The check of the loading of the game data in one real browser, with files that the user chooses in the dialog of the
# system.
class GameDataChecks:
    # Checks the target, whose browser remembers no files at first. keeps_files tells whether the browser gives the page
    # what it needs to read a file again after a change. Uses the dialog, waits on the clock and prints to the output.
    def __init__(self, browser: BrowserTarget, keeps_files: bool, dialog: FileDialog, clock: Clock,
        output: TextIO) -> None:
        self._browser = browser
        self._keeps_files = keeps_files
        self._dialog = dialog
        self._clock = clock
        self._output = output

    # Requires Setup to say that the game data is loaded after the choice of both made-up files, and which version the
    # game has, and the database of the page to hold the icons of the archive. Another program then replaces the
    # archive, and Test again has to load the new one, or to ask for a new choice where the browser keeps no files.
    # Returns whether the check passed.
    def check_loading(self) -> bool:
        # Chooses both files, replaces one and tests them again.
        def steps(session: Session) -> str:
            with tempfile.TemporaryDirectory(dir=Path.home()) as name:
                folder = Path(name).resolve()

                for key, file_name in PLANTED_FILES.items():
                    file = folder / file_name
                    file.write_bytes(PLANTED_CONTENTS[key])
                    self._choose(session, file)
                    self._wait_for_box(session, file_name)

                wait_for_text(session, "load the game data", ready(), LOAD_SECONDS)
                session.waits.wait_until("save the icons", f"a report of the page with the icons {ICON_NAMES}",
                    self._told_icons, lambda told: told == [ICON_NAMES], STEP_SECONDS)
                (folder / ARCHIVE).write_bytes(made_up_archive(CHANGED_VERSION))
                answer = ready(CHANGED_VERSION) if self._keeps_files else CHANGED
                _test_again(session)
                wait_for_text(session, "test the changed archive", answer, LOAD_SECONDS)

            return f"{ready()} The database holds {len(ICON_NAMES)} icons. After a change of the archive: {answer}"

        return passes("the game data loads from the chosen files", self._browser.target, self._clock, self._output,
            steps)

    # The names of the icons in each report of the page about them.
    def _told_icons(self) -> list[Sequence[str]]:
        return [report.names for report in self._browser.reports.all() if report.kind == ReportKind.ICONS]

    # Clicks the first button for the file and chooses the file in the dialog.
    def _choose(self, session: Session, file: Path) -> None:
        name = f"{CHOOSE} {file.name}"
        button = session.waits.wait_until(f"find {name!r}", "one button",
            lambda: _button(session.read_controls(), name), lambda _: True, STEP_SECONDS)
        self._dialog.choose(file, lambda: session.actions.click(button.bounds.center))

    # Waits until the box of the file holds it. The note that comes below the box with it moves the buttons after it.
    def _wait_for_box(self, session: Session, name: str) -> None:
        session.waits.wait_until(f"fill the box of {name}", name,
            lambda: Locators(session.read_controls()).text_box(name).value, lambda value: value == name, STEP_SECONDS)


# The button of the page with the name. Fails the step unless the page has exactly one.
def _button(page: Control, name: str) -> Control:
    found = [control for control in Locators(page).named(name) if control.role == Role.BUTTON]

    if len(found) != 1:
        raise StepFailure(f"find {name!r}", "one button", f"{len(found)}")

    return found[0]


# The names of everything on the page, which are the texts and the names of the controls.
def _names(session: Session) -> list[str]:
    return [control.name for control in session.read_controls().walk()]


# Waits until the page shows the text, for at most the seconds.
def wait_for_text(session: Session, step: str, text: str, seconds: float) -> None:
    session.waits.wait_until(step, text, lambda: _names(session), lambda names: text in names, seconds)


# Clicks TEST_AGAIN once the toast that can cover it is gone and the whole button shows at rest.
def _test_again(session: Session) -> None:
    session.waits.wait_until("wait for the end of the toast", f"no text {PASSED_TITLE!r}", lambda: _names(session),
        lambda names: PASSED_TITLE not in names, STEP_SECONDS)
    button = scroll_to_button(session, TEST_AGAIN, lambda page: _button(page, TEST_AGAIN))
    session.actions.click(button.center)


# Scrolls Setup until the whole button of the name shows, which find finds in the page, and returns its place at rest.
# Goes on only once the page has moved and rests again, because a page that still scrolls can pass the button. A click
# on the category that is open shows it from its top, which brings back a button above the part that shows.
def scroll_to_button(session: Session, name: str, find: Callable[[Control], Control]) -> Rectangle:
    step = f"scroll to {name!r}"

    # The places once the button rests at another place than the last one.
    def read_at_rest(last: Rectangle | None) -> _Look:
        return session.waits.wait_until(step, f"the button at rest at another place than {last}",
            lambda: (_look(session, find), _look(session, find)),
            lambda looks: looks[0] == looks[1] and looks[0].button != last, STEP_SECONDS)[0]

    look = read_at_rest(None)

    for _ in range(MOST_SCROLLS):
        if look.shown.top < look.button.top and bottom(look.button) < bottom(look.shown):
            return look.button

        if look.button.top <= look.shown.top:
            session.actions.click(look.category.center)
        else:
            session.actions.turn_wheel(Point(look.button.center.left, look.shown.center.top), 1)

        look = read_at_rest(look.button)

    raise StepFailure(step, f"the whole button inside {look.shown}", f"{look.button}")


# Where the part of the page that shows, the button of the category Setup and the button that find finds are now. The
# part ends EDGE above the end of the page.
def _look(session: Session, find: Callable[[Control], Control]) -> _Look:
    page = session.read_controls()
    area = Locators(page).page_area(SETTINGS_PAGE)
    return _Look(replace(area, height=bottom(page.bounds) - EDGE - area.top), _button(page, SETUP).bounds,
        find(page).bounds)
