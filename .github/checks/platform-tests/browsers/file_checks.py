import os
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from browsers.browser_target import BrowserTarget
from browsers.checked_session import passes
from browsers.file_buttons import CHOOSE, choose_file, find_button
from browsers.file_dialog import FileDialog
from browsers.game_data_checks import wait_for_text
from browsers.loaded_game_data import ready
from browsers.page_control_reader import controls_outside_page
from browsers.page_toasts import page_toasts
from browsers.planted_files import PLANTED_FILES
from browsers.report_kind import ReportKind
from browsers.start_limits import LOAD_SECONDS, STEP_SECONDS
from browsers.written_files import write_files
from cases.box_marks import BoxMarks
from cases.drag_kind import DragKind
from cases.drag_look import NO_LOOK, DragLook
from cases.foreign_drag import ForeignDrag
from cases.locators import Locators
from cases.new_tab_page import SETTINGS_PAGE
from desktop.box_look import box_look
from desktop.setup_texts import GAME_FILES_SECTION, section_controls
from driver.clock import Clock
from driver.control import Control
from driver.point import Point
from driver.refused_files import GameFileState, refusal_of
from driver.role import Role
from driver.session import Session
from driver.step_failure import StepFailure
from driver.systems import MAC, WINDOWS
from made_up_game_files import made_up_archive

ARCHIVE, MAPPINGS = PLANTED_FILES.values()

# The name under which the app keeps each file.
APP_NAMES = {file: name for name, file in PLANTED_FILES.items()}

# The seconds after which a question of Chrome takes a click. It ignores one in the first half second, which a user can
# have meant for what was there before.
GUARD_SECONDS = 1

# How the name of the button starts that opens the ordinary dialog of Chrome for a file, before the name of the file.
CHOOSE_UNKEPT = "Choose from a blocked folder"

# The game versions in the archives of a folder that Chrome refuses: in the one that the user chooses and in the one
# that the user drops. Setup shows them, and so tells which archive the app has read.
CHOSEN_VERSION = "1.2.4.6"
DROPPED_VERSION = "1.2.4.7"

# Whether a picture of the screen shows the page. It shows an empty one in Safari on the Macs that the tests use.
PICTURES_SHOW_PAGE = sys.platform != MAC

# The page that a user drops in a jump of the pointer. A browser that the app does not stop opens it.
DROPPED_PAGE = "Dropped.html"

# What the error log says once .NET refused that page as the mapping file.
PAGE_REFUSED = refusal_of(GameFileState.PASSED, GameFileState.UNREADABLE)

# The step before a check loads the page again, so that no reload ends a loading. Safari reported an error at a reload
# right after the last drop.
LOAD_STEP = "load the game data of both files"

# The seconds for which nothing may change after a drop beside the boxes and on a page with allowed files.
HOLD_SECONDS = 2

# What Setup says below the box of a file that the browser does not remember.
UNKEPT_NOTE = "The app cannot remember {}. Choose the file again the next time you open the app."

# The toast that tells that the browser opens no dialog.
SMALL_WINDOW_TOAST = ["The window is too small for the dialog",
    "The browser opens no dialog in so small a window. Make the window larger, or drop the file on its box."]

# The button of the toast and of Setup that asks for the permission to read the remembered files.
ALLOW = "Allow access"

# How often a check loads the page at most until Chrome needs its question. Chrome can keep the permission of the page
# before over a reload, and the files then rightly come back without one.
MOST_LOADS = 8

# What Chrome shows for a file in a folder that it refuses, with the button that ends that, and its answer that allows
# the files on every visit.
REFUSAL = "Can't open this file"
CANCEL = "Cancel"
EVERY_VISIT = "Allow on every visit"


# A folder that Chrome refuses, in which Steam puts the games.
def refused_folder() -> Path:
    if sys.platform == WINDOWS:
        return Path(os.environ["ProgramFiles(x86)"])

    folder = Path.home() / ".local" / "share"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


# The checks of the choice of the game files in one real browser, with the dialogs of the system, drags from another
# program and the questions of the browser. Each returns whether it passed.
class FileChecks:
    # Checks the target, whose browser remembers no files at first. Uses the dialog and the drag, has the browser load
    # the page again with reload, measures time with the clock and prints to the output.
    def __init__(self, browser: BrowserTarget, dialog: FileDialog, drag: ForeignDrag, reload: Callable[[Session], None],
        clock: Clock, output: TextIO) -> None:
        self._browser = browser
        self._dialog = dialog
        self._drag = drag
        self._reload = reload
        self._clock = clock
        self._output = output

    # Requires Chrome to refuse a file in a folder of Steam, Setup to offer the ordinary dialog for it, the game data to
    # load from it, and the browser to remember the files of other folders: after one question on a later visit, and
    # without one on the visit after that. A file that is gone by then is missing. Requires the marks of the boxes too.
    def check_remembered_files(self) -> bool:
        # Chooses, drops and loads the page again.
        def steps(session: Session) -> str:
            with (tempfile.TemporaryDirectory(dir=Path.home()) as folder,
                tempfile.TemporaryDirectory(dir=refused_folder()) as refused):
                files = write_files(folder)
                refused_archive = Path(refused).resolve() / ARCHIVE
                refused_archive.write_bytes(made_up_archive(CHOSEN_VERSION))
                self._check_empty_boxes(session)
                self._choose_refused(session, refused_archive)
                self._drop_after_jumps(session, folder, is_kept=True)
                self._drop(session, MAPPINGS, files[MAPPINGS], is_kept=True)
                wait_for_text(session, "load the archive chosen in the refused folder", ready(CHOSEN_VERSION),
                    LOAD_SECONDS)
                self._replace_refused(session, files[ARCHIVE], refused_archive)
                loads = self._allow_every_visit(session)
                files[ARCHIVE].unlink()
                self._reload(session)
                self._wait_for_page(session, "load the page without the archive", SETTINGS_PAGE)

            return f"one question after {loads} loads, and none on the visit after it"

        return self._passes("the browser remembers the game files", steps)

    # Requires a browser that remembers no file to take one from its dialog and one from a drag for this visit, to say
    # so, and to load their game data. Requires the marks of the boxes too.
    def check_files_of_one_visit(self) -> bool:
        # Chooses, drops and loads the page again.
        def steps(session: Session) -> str:
            with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
                files = write_files(folder)
                self._check_empty_boxes(session)
                choose_file(session, self._dialog, files[ARCHIVE])
                self._wait_for_box(session, ARCHIVE, ARCHIVE, is_kept=False)
                self._drop_after_jumps(session, folder, is_kept=False)
                self._drop(session, MAPPINGS, files[MAPPINGS], is_kept=False)
                wait_for_text(session, LOAD_STEP, ready(), LOAD_SECONDS)
                self._reload(session)
                self._wait_for_empty_boxes(session, "load the page again")

            return "both files for one visit, with their game data"

        return self._passes("the game files work for one visit", steps)

    # Requires a click on the button of a file in a small window to bring a dialog, or else the toast that tells what
    # the user can do. Chrome 157 to 159 open no dialog there. The browser of the target remembers both files at first,
    # so that no other toast shows.
    def check_small_window(self) -> bool:
        # Opens Setup, clicks the button and returns what came.
        def steps(session: Session) -> str:
            session.actions.click(Locators(session.read_controls()).settings_button().bounds.center)
            button = find_button(session, f"{CHOOSE} {ARCHIVE}")
            losses = self._dialog.focus_losses()
            session.actions.click(button.bounds.center)
            has_dialog, _ = self._wait(session, "choose a file in a small window",
                f"a page without the focus or the toast {SMALL_WINDOW_TOAST}",
                lambda: (self._dialog.focus_losses() > losses, page_toasts(session.read_controls())),
                lambda state: state[0] or state[1] == [SMALL_WINDOW_TOAST])
            return "a dialog" if has_dialog else f"the toast {SMALL_WINDOW_TOAST}"

        return self._passes("a click in a small window brings a dialog or a toast", steps)

    # Waits until both boxes show and are empty.
    def _wait_for_empty_boxes(self, session: Session, step: str) -> None:
        self._wait(session, step, "two empty boxes",
            lambda: [_box(session, name).value for name in PLANTED_FILES.values()], lambda values: values == ["", ""])

    # Requires both boxes to be empty at the start and to glow.
    def _check_empty_boxes(self, session: Session) -> None:
        step = "start without files"
        self._wait_for_empty_boxes(session, step)
        _look(session, step).check()

    # Runs the steps in a session of the name.
    def _passes(self, name: str, steps: Callable[[Session], str]) -> bool:
        return passes(name, self._browser.target, self._clock, self._output, steps)

    # Chooses the archive of the refused folder in the first dialog, which Chrome refuses, and in the ordinary one,
    # which takes it for this visit.
    def _choose_refused(self, session: Session, refused: Path) -> None:
        choose_file(session, self._dialog, refused)
        self._click_in_browser(session, "end the refusal of the folder", CANCEL, REFUSAL)
        self._wait(session, "end the refusal of the folder", "an empty box", lambda: _box(session, ARCHIVE).value,
            lambda value: value == "")
        choose_file(session, self._dialog, refused, CHOOSE_UNKEPT)
        self._wait_for_box(session, ARCHIVE, ARCHIVE, is_kept=False)

    # Chooses the other archive in the first dialog, which remembers it, drops a new one of the refused folder, which
    # Chrome can read on this visit alone, and at last the other one again. Requires the game data of each to load.
    def _replace_refused(self, session: Session, archive: Path, refused: Path) -> None:
        choose_file(session, self._dialog, archive)
        self._wait_for_box(session, ARCHIVE, ARCHIVE, is_kept=True)
        wait_for_text(session, LOAD_STEP, ready(), LOAD_SECONDS)
        refused.write_bytes(made_up_archive(DROPPED_VERSION))
        self._drop(session, ARCHIVE, refused, is_kept=False)
        wait_for_text(session, "load the archive dropped from the refused folder", ready(DROPPED_VERSION),
            LOAD_SECONDS)
        self._drop(session, ARCHIVE, archive, is_kept=True)
        wait_for_text(session, LOAD_STEP, ready(), LOAD_SECONDS)

    # Loads the page again until Chrome needs the permission to read the remembered files, and returns how many loads
    # that took. Setup is open then. Requires the game data to load on each visit without the need. Fails the step when
    # none of MOST_LOADS brings it.
    def _load_until_asked(self, session: Session) -> int:
        step = "load the page until the files need a permission"

        for load in range(1, MOST_LOADS + 1):
            self._reload(session)
            session.actions.click(Locators(session.read_controls()).settings_button().bounds.center)
            names = session.waits.wait_until(step, f"{ALLOW!r} or {ready()!r}",
                lambda: {control.name for control in session.read_controls().walk()},
                lambda names: ALLOW in names or ready() in names, LOAD_SECONDS)

            if ALLOW in names:
                return load

        raise StepFailure(step, f"a button {ALLOW!r}", f"the files without one after each of {MOST_LOADS} loads")

    # Loads the page until the files need a permission, answers the question of the browser after one click on the
    # toast, and loads the page once more, which then has no question. Returns how many loads the need took.
    def _allow_every_visit(self, session: Session) -> int:
        loads = self._load_until_asked(session)
        button = self._wait(session, "load the page with remembered files", f"a toast with {ALLOW!r}",
            lambda: _toast_buttons(session, ALLOW), lambda buttons: len(buttons) == 1)[0]
        session.actions.click(button.bounds.center)
        self._click_in_browser(session, "allow the files on every visit", EVERY_VISIT)
        self._wait(session, "allow the files on every visit", "no question in the page", lambda: _named(session, ALLOW),
            lambda buttons: not buttons)
        self._reload(session)
        session.waits.hold("load the page with allowed files", "the search box and no question",
            lambda: (Locators(session.read_controls()).search_box().value, _named(session, ALLOW)),
            lambda state: state == ("", []), HOLD_SECONDS)
        return loads

    # Drops a page on the tab strip, where nothing may change, and on the empty box of the mapping file, which takes it.
    # The pointer comes from the other of the two places in one move, and the button is released without a further one.
    # Then waits until the error log tells that .NET refused the page.
    def _drop_after_jumps(self, session: Session, folder: str, is_kept: bool) -> None:
        page = Path(folder).resolve() / DROPPED_PAGE
        page.write_text("<!DOCTYPE html><title>Dropped</title><p>Dropped</p>")
        beside = Locators(session.read_controls()).strip().tab(0).bounds.center
        self._drag.drop(DragKind.ADDRESS, page.as_uri(), session.read_window().bounds, beside,
            jump_from=_place_of_drop(session, MAPPINGS), look=_look(session, "hold a page beside the boxes"))
        session.waits.hold("drop a page beside the boxes after a jump", "an empty box",
            lambda: _box(session, MAPPINGS).value, lambda value: value == "", HOLD_SECONDS)
        session.waits.expect_error(PAGE_REFUSED)
        self._drop(session, MAPPINGS, page, is_kept, jump_from=beside)
        session.waits.wait_for_expected_errors("drop a page on the box of the mapping file", LOAD_SECONDS)

    # Drops the file on the box of the name and waits for it there. With jump_from, the pointer comes from there in one
    # move. Setup shows a file as remembered before the browser has saved it, so this then waits for its report.
    def _drop(self, session: Session, name: str, file: Path, is_kept: bool, jump_from: Point | None = None) -> None:
        saves = self._saves_of(name)
        self._drag.drop(DragKind.ADDRESS, file.as_uri(), session.read_window().bounds, _place_of_drop(session, name),
            jump_from, _look(session, f"hold {file.name} over the box of {name}", name))
        self._wait_for_box(session, name, file.name, is_kept)

        if is_kept:
            self._wait_for_save(session, name, saves)

    # Waits until the browser has saved the file of the name more often than before.
    def _wait_for_save(self, session: Session, name: str, before: int) -> None:
        self._wait(session, f"save {name} for the next visit", f"more than {before} reports of a saved file",
            lambda: self._saves_of(name), lambda count: count > before)

    # How often the browser has saved the file of the name since the start of the app.
    def _saves_of(self, name: str) -> int:
        return sum(report.kind == ReportKind.FILE_KEPT and report.name == APP_NAMES[name]
            for report in self._browser.reports.all())

    # Waits until the box of the name holds the text, which is the name of the chosen file, and Setup says below it
    # whether the browser remembers the file.
    def _wait_for_box(self, session: Session, name: str, text: str, is_kept: bool) -> None:
        note = UNKEPT_NOTE.format(name)
        self._wait(session, f"put {text} into the box of {name}",
            f"the name of the file, and that the browser remembers it: {is_kept}",
            lambda: (_box(session, name).value, not Locators(session.read_controls()).named(note)),
            lambda state: state == (text, is_kept))

    # Waits until the selected tab has the title.
    def _wait_for_page(self, session: Session, step: str, title: str) -> None:
        self._wait(session, step, f"a selected tab {title!r}",
            lambda: [control.name for control in session.read_controls().walk()
                if control.role == Role.TAB and control.selected],
            lambda names: names == [title])

    # Clicks the button of the browser itself with the name, once the browser also shows the text and takes a click.
    def _click_in_browser(self, session: Session, step: str, name: str, text: str = "") -> None:
        controls = self._wait(session, step, f"the button {name!r} of the browser and {text!r}",
            lambda: {control.name: control
                for control in controls_outside_page(self._browser.driver.window_controls.read_controls())},
            lambda controls: name in controls and (not text or text in controls))
        self._clock.sleep(GUARD_SECONDS)
        session.actions.click(controls[name].bounds.center)

    # Reads until accept takes the value, for at most STEP_SECONDS, and returns it.
    def _wait[Value](self, session: Session, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool]) -> Value:
        return session.waits.wait_until(step, expected, read, accept, STEP_SECONDS)


# The buttons of the page with the name.
def _named(session: Session, name: str) -> list[Control]:
    return Locators(session.read_controls()).buttons(name)


# The buttons with the name outside the section of Setup about the game files, which are those of toasts.
def _toast_buttons(session: Session, name: str) -> list[Control]:
    page = session.read_controls()
    inside = list(section_controls(page, GAME_FILES_SECTION))
    return [button for button in Locators(page).buttons(name) if button not in inside]


# Where a drop on the box of the file ends: at its button, which the window of the drag does not cover.
def _place_of_drop(session: Session, name: str) -> Point:
    return _named(session, f"{CHOOSE} {name}")[0].bounds.center


# A look at the marks of the boxes as they are at rest or while the user holds a file, over the box of the name if one
# is given. An empty box glows, because the app needs its file, and no other one does. The box of the name alone has the
# dashed line. No look where pictures do not show the page.
def _look(session: Session, step: str, over: str | None = None) -> DragLook:
    if not PICTURES_SHOW_PAGE:
        return NO_LOOK

    locators = Locators(session.read_controls())
    names = PLANTED_FILES.values()
    return box_look(session, step, {name: locators.button(f"{CHOOSE} {name}") for name in names},
        {name: BoxMarks(locators.text_box(name).value == "", name == over) for name in names})


# The text box of the file. Fails the step when the page shows none.
def _box(session: Session, name: str) -> Control:
    return Locators(session.read_controls()).text_box(name)
