import sys
import tempfile
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from pathlib import Path
from typing import NamedTuple, TextIO

from browsers.browser_target import BrowserTarget
from browsers.checked_session import passes
from browsers.file_buttons import choose_file
from browsers.file_dialog import FileDialog
from browsers.loaded_game_data import ICON_NAMES, ready
from browsers.page_toasts import page_toasts
from browsers.planted_files import PLANTED_FILES
from browsers.report_kind import ReportKind
from browsers.start_limits import LOAD_SECONDS, STEP_SECONDS
from browsers.written_files import write_files, write_other_file
from cases.category_cases import SETUP
from cases.geometry import bottom
from cases.locators import Locators
from cases.messages import close_messages
from cases.new_tab_page import SETTINGS_PAGE
from cases.plus_highlight import TakePicture, wait_for_highlight
from cases.settings_page import shows_whole
from desktop.kept_files import ARCHIVE_WITHOUT_TABLE, MISSING_TABLE
from desktop.newest_files import NewestFiles, write_archives
from desktop.setup_texts import (LOADING_FAILED, MAPPINGS_ADVICE, OLD_MAPPINGS, OLD_MAPPINGS_TITLE, PASSED_TITLE,
    TEST_AGAIN, VERSION_TEXT, VERSION_TITLE)
from driver.clock import Clock
from driver.control import Control
from driver.point import Point
from driver.rectangle import Rectangle
from driver.refused_files import GameFileState, refusal_of
from driver.session import Session
from driver.step_failure import StepFailure
from driver.systems import LINUX, WINDOWS
from made_up_game_files import LATER_VERSION, made_up_archive

ARCHIVE, MAPPINGS = PLANTED_FILES.values()

# The warning about an archive that changed in a browser that does not keep it.
CHANGED = f"{ARCHIVE} has changed since you chose it. Choose the file again now."

# What stands below the box of a file that the browser does not keep.
UNKEPT_NOTE = "The app cannot remember {}. Choose the file again the next time you open the app."

# The game version of the archive that replaces the first one. It is longer than that of the first, so that the archive
# has another end, as one of the game has after an update. A made-up archive holds no checksum there.
CHANGED_VERSION = "1.2.4.15"

# The icons of each archive in the check of the newest files, by the system. On the machines of GitHub the second choice
# came 5 seconds after the loading began on Windows and 7 on Linux, most of which are waits for the dialog. The loading
# lasted at least 23 seconds in Chrome and 39 in Firefox on Windows, and 26 and 29 on Linux.
ICON_COUNTS = {WINDOWS: 3000, LINUX: 6000}

# The seconds for each loading of these archives. The limit only ends a hang.
MANY_ICONS_SECONDS = 2 * LOAD_SECONDS

# The toast about a mapping file from before an update of the game, and the one about the version after it, which
# advises a new mapping file.
OLD_MAPPINGS_TOAST = [OLD_MAPPINGS_TITLE, OLD_MAPPINGS]
VERSION_TOAST = [VERSION_TITLE, f"{VERSION_TEXT.format(LATER_VERSION)}{MAPPINGS_ADVICE}"]

# How far above the end of the page a button has to end, because a bar of the app covers what is lower.
EDGE = 40

# How often the page may scroll on the way to a button. The limit only ends a hang.
MOST_SCROLLS = 100


# The places of one look at Setup: the part of the page that shows, the button of the category Setup and the button to
# which the page scrolls.
class _Look(NamedTuple):
    shown: Rectangle
    category: Rectangle
    button: Rectangle


# The checks of the test and the loading of the game data in one real browser, with files that the user chooses in the
# dialog of the system. Each returns whether it passed.
class GameDataChecks:
    # Checks the target, whose browser remembers no files at first. keeps_files tells whether the browser gives the page
    # what it needs to read a file again after a change, and take_picture is None where no picture shows the page. Uses
    # the dialog, waits on the clock and prints to the output.
    def __init__(self, browser: BrowserTarget, keeps_files: bool, take_picture: TakePicture | None,
        dialog: FileDialog, clock: Clock, output: TextIO) -> None:
        self._browser = browser
        self._keeps_files = keeps_files
        self._take_picture = take_picture
        self._dialog = dialog
        self._clock = clock
        self._output = output

    # Requires Setup to say that the game data is loaded after the choice of both made-up files, and which version the
    # game has, and the database of the page to hold the icons of the archive. Another program then replaces the
    # archive, and Test again has to load the new one, or to ask for a new choice where the browser keeps no files. The
    # New tab button is highlighted while the user can go on, until a click on it.
    def check_loading(self) -> bool:
        # Chooses both files, replaces one and tests them again.
        def steps(session: Session) -> str:
            with tempfile.TemporaryDirectory(dir=Path.home()) as name:
                self._check_highlight(session, "start without files", False)
                files = write_files(name)
                self._choose_files(session, files.values())
                session.waits.wait_until("save the icons", f"a report of the page with the icons {ICON_NAMES}",
                    self._told_icons, lambda told: told == [ICON_NAMES], STEP_SECONDS)
                self._check_highlight(session, "load the game data", True)

                if self._take_picture is not None:
                    self._check_failed_loading(session, name, files[ARCHIVE])

                files[ARCHIVE].write_bytes(made_up_archive(CHANGED_VERSION))
                answer = ready(CHANGED_VERSION) if self._keeps_files else CHANGED
                _test_again(session)
                wait_for_text(session, "test the changed archive", answer, LOAD_SECONDS)

                if self._take_picture is not None:
                    self._check_click(session)

            return f"{ready()} The database holds {len(ICON_NAMES)} icons. After a change of the archive: {answer}"

        return self._passes("the game data loads from the chosen files", steps)

    # The user chooses an archive whose loading lasts, and one of a later version during the loading. Requires Setup to
    # tell of the later version alone.
    def check_newest_files(self) -> bool:
        # Chooses the mapping file and then both archives.
        def steps(session: Session) -> str:
            with tempfile.TemporaryDirectory(dir=Path.home()) as name:
                files = write_files(name)
                newest = files[ARCHIVE].parent / "Newest" / ARCHIVE
                newest.parent.mkdir()
                write_archives(files[ARCHIVE], newest, ICON_COUNTS[sys.platform])
                choose_file(session, self._dialog, files[MAPPINGS])
                self._wait_for_box(session, MAPPINGS)
                choose_file(session, self._dialog, files[ARCHIVE])
                setup = NewestFiles(session, self._clock, MANY_ICONS_SECONDS)
                setup.wait_for_loading()
                choose_file(session, self._dialog, newest)

                # The page reports the icons as soon as Setup says that the first archive is loaded.
                if self._told_icons():
                    raise setup.ended_early()

                return setup.wait_for_newest(lambda: bool(self._told_icons()))

        return self._passes("only the newest game files count", steps)

    # The user has a pair that works, chooses a mapping file from before an update of the game and closes the toast.
    # Requires the archive from after the update to bring two toasts at once, of which that about the new version
    # advises a new mapping file.
    def check_updated_game(self) -> bool:
        # Chooses the pair and then both files with the fault.
        def steps(session: Session) -> str:
            with tempfile.TemporaryDirectory(dir=Path.home()) as name:
                self._choose_files(session, write_files(name).values())
                self._check_refusal(session, "choose an old mapping file",
                    write_other_file(name, "mappings_old.usmap", MAPPINGS), OLD_MAPPINGS_TOAST)
                close_messages(session, STEP_SECONDS)
                self._check_refusal(session, "choose the archive of an updated game",
                    write_other_file(name, "archive_updated.pak", ARCHIVE), OLD_MAPPINGS_TOAST, VERSION_TOAST)

            return f"{OLD_MAPPINGS_TOAST} and {VERSION_TOAST}"

        return self._passes("an update of the game brings both toasts", steps)

    # Runs the steps in a session of the name.
    def _passes(self, name: str, steps: Callable[[Session], str]) -> bool:
        return passes(name, self._browser.target, self._clock, self._output, steps)

    # Chooses the files of a pair that works, and waits until their data is loaded.
    def _choose_files(self, session: Session, files: Iterable[Path]) -> None:
        for file in files:
            choose_file(session, self._dialog, file)
            self._wait_for_box(session, file.name)

        wait_for_text(session, "load the game data", ready(), LOAD_SECONDS)

    # Chooses a file with which the mapping file does not fit the game, and requires exactly the toasts and the error in
    # the error log.
    def _check_refusal(self, session: Session, step: str, file: Path, *toasts: list[str]) -> None:
        session.waits.expect_error(refusal_of(GameFileState.PASSED, GameFileState.OUT_OF_DATE))
        choose_file(session, self._dialog, file)
        session.waits.wait_until(step, f"the toasts {toasts}", lambda: page_toasts(session.read_controls()),
            lambda shown: sorted(shown) == sorted(toasts), LOAD_SECONDS)
        session.waits.wait_for_expected_errors(step, STEP_SECONDS)

    # Chooses an archive in the folder whose loading fails, which ends the highlight of the New tab button, and then the
    # good archive again, which brings it back.
    def _check_failed_loading(self, session: Session, folder: str, archive: Path) -> None:
        step = "choose an archive whose loading fails"
        session.waits.expect_error(MISSING_TABLE)
        choose_file(session, self._dialog, write_other_file(folder, ARCHIVE_WITHOUT_TABLE, ARCHIVE))
        wait_for_text(session, step, LOADING_FAILED, LOAD_SECONDS)
        session.waits.wait_for_expected_errors(step, STEP_SECONDS)
        self._check_highlight(session, step, False)
        step = "choose the first archive again"
        choose_file(session, self._dialog, archive)
        wait_for_text(session, step, ready(), LOAD_SECONDS)
        self._check_highlight(session, step, True)

    # Clicks the New tab button, which ends its highlight.
    def _check_click(self, session: Session) -> None:
        session.actions.click(Locators(session.read_controls()).strip().plus.bounds.center)
        self._check_highlight(session, "click the New tab button", False)

    # Waits until the New tab button is highlighted or no longer is, where a picture shows it.
    def _check_highlight(self, session: Session, step: str, highlighted: bool) -> None:
        if self._take_picture is not None:
            wait_for_highlight(session, self._take_picture, step, highlighted)

    # The names of the icons in each report of the page about them.
    def _told_icons(self) -> list[Sequence[str]]:
        return [report.names for report in self._browser.reports.all() if report.kind == ReportKind.ICONS]

    # Waits until the box of the file holds it and, where the browser keeps no file, the note below the box says so. The
    # note comes a moment after the file and moves the buttons below it, so that a click before then could miss them.
    def _wait_for_box(self, session: Session, name: str) -> None:
        note = UNKEPT_NOTE.format(name)

        # What the box holds, and whether the browser keeps it.
        def read() -> tuple[str, bool]:
            page = Locators(session.read_controls())
            return page.text_box(name).value, not page.named(note)

        session.waits.wait_until(f"fill the box of {name}", f"{name}, which the browser keeps: {self._keeps_files}",
            read, lambda state: state == (name, self._keeps_files), STEP_SECONDS)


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
    button = scroll_to_button(session, TEST_AGAIN, lambda page: Locators(page).button(TEST_AGAIN))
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
        if shows_whole(look.shown, look.button):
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
    locators = Locators(page)
    area = locators.page_area(SETTINGS_PAGE)
    return _Look(replace(area, height=bottom(page.bounds) - EDGE - area.top), locators.button(SETUP).bounds,
        find(page).bounds)
