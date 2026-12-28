# Live tests of the choice of the two game files on Setup of the published desktop app: typed paths, the dialog of the
# system, dropped files and the files of the start before. live_desktop.py runs them.
import json
import sys
import tempfile
import unittest
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

from cases.box_marks import BoxMarks
from cases.case_context import CaseContext
from cases.drag_kind import DragKind
from cases.drag_look import DragLook
from cases.locators import Locators
from cases.messages import close_messages
from cases.new_tab_page import SETTINGS_PAGE
from cases.settings_page import CLICK_SETTINGS_BUTTON, scroll_back_to_text_box, shows_whole
from desktop.box_look import box_look
from desktop.file_dialog import FileDialog
from desktop.kept_files import FILE_NAMES, keep_game_files
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.type_list_dialog import TypeListDialog
from desktop.window_steps import controls, wait_for_window
from desktop.window_test_case import WindowTestCase
from driver.app_data import CLOSE_MESSAGE, settings_path
from driver.control import Control
from driver.key import Key
from driver.limits import DIALOG_SECONDS
from driver.refused_files import GameFileState, refusal_of
from driver.role import Role
from driver.session import Session
from driver.systems import MAC, WINDOWS
from system_drag import SystemDrag
from text_files import ENCODING

# The names of the two files on the disk, in the order of their boxes, and their places in that order.
NAMES = tuple(FILE_NAMES.values())
ARCHIVE, MAPPINGS = range(len(NAMES))

# What the warning beside a box says about a file that the user did not choose, about one that is not there, about a
# folder and about a file that the system does not let the app read.
EMPTY = "The app needs {0} to read the game data. Choose the file in its box on Setup."
MISSING = "{0} is not at its place anymore, or the path is wrong. Choose the file again."
IS_FOLDER = "You chose a folder. Choose the file {0} in it."
UNREADABLE = "The app is not allowed to read {0}, or another program blocks it. Close the game, or choose a copy."

# What the error log says about such a file, before the error of the system.
NOT_READ = "The app cannot read {0}: "

# The names of the button that opens the dialog for a file and of the switch on a Mac, and the name that the dialog
# gives the type of the archive.
CHOOSE = "Choose file {0}"
ALL_FILES_SWITCH = "Show all files in the dialog"
ARCHIVE_TYPE = "Archives"

# A file on a server at an address that belongs to no computer, and the seconds in which the dialog has to open all the
# same. Windows looks for such a server for about 21 seconds.
UNANSWERED_FILE = r"\\192.0.2.1\share\Pal-Windows.pak"
SOON_SECONDS = 10

# The archive on a network drive that the system did not connect again, as the start before kept its path. On Windows no
# drive has the letter then, and on macOS the folder of the drive is missing.
GONE_DRIVE_FILES = {WINDOWS: r"P:\Games\Pal-Windows.pak", MAC: "/Volumes/Gone Drive/Pal-Windows.pak"}

# A file with the ending of no game file, which no program of the system knows, and what the error log says once .NET
# refused it as the archive beside a mapping file that passes. Below them, the step in which a test picks it.
OTHER_FILE = "Other.unknown"
OTHER_REFUSED = refusal_of(GameFileState.UNREADABLE, GameFileState.NOT_TESTED)
PICK_OTHER_FILE = "pick a file of no type"

# The seconds for which the dialog stays open. In these the host asks the page more than once whether it still answers,
# and would ask the user about a restart after 10 seconds without one.
OPEN_SECONDS = 30

# The seconds for which nothing may change after a drop, and for which a dialog that refuses a file has to stay open.
HOLD_SECONDS = 1

# The keys that change the size of the page, each with how often a test presses it and the scale of the page then.
SCALE_KEYS = (("-", 5, 0.5), ("0", 1, 1.0), ("=", 1, 1.1))


# The boxes of the two game files.
class GameFilesTests(WindowTestCase):
    # Makes a folder with OTHER_FILE and both game files, which the user chose before.
    def setUp(self) -> None:
        super().setUp()
        folder = self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))
        self.folder = Path(folder).resolve()
        self.other = self.folder / OTHER_FILE
        self.other.write_text(OTHER_FILE, ENCODING)
        self.files = [str(self.folder / name) for name in NAMES]
        keep_game_files(self.folder)

    # Waits until the boxes hold the values and the warnings beside them are those given.
    def wait_for_boxes(self, session: Session, step: str, values: list[str], warnings: list[str]) -> None:
        session.waits.wait_until(step, f"the boxes with {values} and the warnings {warnings}",
            lambda: read_boxes(session), lambda found: found == (values, warnings), WAIT_SECONDS)

    # Waits until the window holds as many buttons of the name, and returns them.
    def wait_for_buttons(self, session: Session, step: str, name: str, count: int) -> list[Control]:
        return session.waits.wait_until(step, f"{count} buttons {name!r}",
            lambda: Locators(session.read_controls()).buttons(name), lambda found: len(found) == count, WAIT_SECONDS)

    # A session of an app that opens Setup at its start, whose boxes then have the values and the warnings, and whose
    # error log gets one entry with each of the errors. Closes the message about each file, because the messages can
    # cover the buttons.
    @contextmanager
    def setup_session(self, values: list[str], warnings: list[str], *errors: str) -> Iterator[Session]:
        step = "start the app"

        with self.session() as session:
            for error in errors:
                session.waits.expect_error(error)

            self.wait_for_shown(session)
            self.wait_for_boxes(session, step, values, warnings)
            self.wait_for_buttons(session, "look for the messages", CLOSE_MESSAGE, len(warnings))
            close_messages(session, WAIT_SECONDS)
            session.waits.wait_for_expected_errors(step, WAIT_SECONDS)
            yield session

    # A session of an app that starts as for a new user, who chose no file yet and has no folder of the settings.
    def new_user_session(self) -> AbstractContextManager[Session]:
        self.remove_folder(settings_path().parent)
        return self.setup_session(["", ""], [EMPTY.format(name) for name in NAMES])

    # Lets the app start as after one in which the user chose the archive at the path.
    def keep_archive(self, path: str) -> None:
        self.files[ARCHIVE] = path
        settings_path().write_text(json.dumps(dict(zip(FILE_NAMES, self.files, strict=True))), ENCODING)

    # Opens Setup in an app that started with the New Tab page, and waits until its boxes hold the files and each of
    # them has its button for the dialog.
    def open_setup_with_files(self, session: Session) -> None:
        self.wait_for_ui(session)
        self.open_settings_page(session)
        self.wait_for_boxes(session, CLICK_SETTINGS_BUTTON, self.files, [])

        for box in (ARCHIVE, MAPPINGS):
            self.dialog_button(session, box)

    # The button of the box that opens the dialog, by its name, which holds that of the file.
    def dialog_button(self, session: Session, box: int) -> Control:
        button, = self.wait_for_buttons(session, "look for the button of the box", CHOOSE.format(NAMES[box]), 1)
        return button

    # Scrolls to the box and returns its button for the dialog. A drop there leaves room at the right for the window of
    # the drag, clear of the left ends of the boxes, which show their marks.
    def button_in_view(self, session: Session, steps: CaseContext, box: int) -> Control:
        scroll_back_to_text_box(steps, NAMES[box])
        return self.dialog_button(session, box)

    # A look at the marks of the boxes that the page shows, of which those in glowing glow and the box over, if any,
    # alone has the dashed line, because the user holds a file over it. The page has to show that box, or else the last
    # one. On a page of a large scale, the other box can lie outside.
    def look(self, session: Session, step: str, glowing: tuple[int, ...], over: int | None = None) -> DragLook:
        locators = Locators(session.read_controls())
        page = locators.page_area(SETTINGS_PAGE)
        buttons = {box: locators.button(CHOOSE.format(name)) for box, name in enumerate(NAMES)}
        shown = {box: button for box, button in buttons.items() if shows_whole(page, button.bounds)}
        self.assertIn(MAPPINGS if over is None else over, shown)
        return box_look(session, step, {NAMES[box]: button for box, button in shown.items()},
            {NAMES[box]: BoxMarks(box in glowing, box == over) for box in shown})

    # Types the text in the place of the one in the box, and presses Enter.
    def type_path(self, session: Session, box: int, text: str) -> None:
        self.enter_path(session, NAMES[box], text)

    # Opens the dialog of the box, and waits until it has the keys.
    def open_dialog(self, session: Session, box: int) -> FileDialog:
        session.actions.click(self.dialog_button(session, box).bounds.center)
        dialog = self.system.file_dialog(self.target)
        session.waits.wait_until("click the button of the box", "a dialog of the app's window with the keys",
            lambda: dialog.is_open() and dialog.read_window().foreground, bool, DIALOG_SECONDS)
        return dialog

    # Waits until the dialog closed and the app's window has the keys again.
    def wait_for_close(self, session: Session, step: str, dialog: FileDialog) -> None:
        session.waits.wait_until(step, "no dialog", dialog.is_open, lambda is_open: not is_open, DIALOG_SECONDS)
        wait_for_window(session, step, "the app window in the foreground", lambda window: window.foreground)

    # Closes the dialog with Escape.
    def cancel(self, session: Session, dialog: FileDialog) -> None:
        dialog.cancel()
        self.wait_for_close(session, "press Escape", dialog)

    # Chooses the file in the dialog of the box.
    def choose(self, session: Session, box: int, path: str) -> None:
        dialog = self.open_dialog(session, box)
        dialog.choose(Path(path))
        self.wait_for_close(session, f"choose {path}", dialog)

    # Waits until the list of the dialog shows the name of the file, whose folder is then the one of the dialog.
    def wait_for_name(self, session: Session, dialog: FileDialog, name: str) -> None:
        session.waits.wait_until("look into the dialog", f"{name!r} in its list", dialog.names,
            lambda names: name in names, DIALOG_SECONDS)

    # Picks OTHER_FILE in the list of the dialog, once it shows there.
    def pick_other_file(self, session: Session, dialog: FileDialog) -> None:
        self.wait_for_name(session, dialog, OTHER_FILE)
        dialog.pick(OTHER_FILE)

    # Picks OTHER_FILE in the dialog of the archive, which takes it, and waits until its box holds the file and the
    # error log tells that .NET refused it.
    def choose_other_file(self, session: Session, dialog: FileDialog) -> None:
        session.waits.expect_error(OTHER_REFUSED)
        self.pick_other_file(session, dialog)
        self.wait_for_close(session, PICK_OTHER_FILE, dialog)
        self.wait_for_boxes(session, PICK_OTHER_FILE, [str(self.other), self.files[MAPPINGS]], [])
        session.waits.wait_for_expected_errors(PICK_OTHER_FILE, START_SECONDS)

    # Drops a new file on each box and one on the tab strip, and checks that the box under the pointer alone is marked
    # before the drop and takes the file, and that the error log tells once that .NET refused the files.
    def check_drops(self, session: Session, steps: CaseContext, name: str) -> None:
        drag = SystemDrag(self.system.free_input_device(self.target), self.target.window_reader, self.clock)
        expected, _ = read_boxes(session)

        for box in (ARCHIVE, MAPPINGS, None):
            target = first_tab(session) if box is None else self.button_in_view(session, steps, box)
            file = self.folder / f"{name} {box}{OTHER_FILE}"
            file.write_text(OTHER_FILE, ENCODING)

            if box is not None:
                expected[box] = str(file)
                mappings_state = (GameFileState.NOT_TESTED if expected[MAPPINGS] == self.files[MAPPINGS]
                    else GameFileState.UNREADABLE)
                session.waits.expect_error(refusal_of(GameFileState.UNREADABLE, mappings_state))

            drag.drop(DragKind.ADDRESS, file.as_uri(), session.read_window().bounds, target.bounds.center,
                look=self.look(session, f"hold {file.name!r}", (), box))
            step = f"drop {file.name!r}"
            self.wait_for_boxes(session, step, expected, [])
            session.waits.hold(step, f"the boxes with {expected}", lambda: read_boxes(session)[0],
                lambda values: values == expected, HOLD_SECONDS)
            session.waits.wait_for_expected_errors(step, START_SECONDS)

    # Checks the drops on a page of each scale of SCALE_KEYS.
    def check_drops_at_each_scale(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            self.open_setup_with_files(session)
            width = self.plus_width(session)

            for key, presses, scale in SCALE_KEYS:
                self.scale_page(session, key, presses, scale, width)
                self.check_drops(session, steps, f"{scale}")

    # A new user types a path that leads nowhere, one that leads to a folder and then those of the files. Each box glows
    # until it has its file. The next start has the files and opens the New Tab page.
    def test_typed_paths_are_there_at_the_next_start(self) -> None:
        archive, mappings = self.files
        missing, empty = str(self.folder / "Gone" / NAMES[ARCHIVE]), EMPTY.format(NAMES[MAPPINGS])

        with self.new_user_session() as session:
            self.look(session, "start without files", (ARCHIVE, MAPPINGS)).check()
            self.type_path(session, ARCHIVE, missing)
            self.wait_for_boxes(session, "type a path without a file", [missing, ""],
                [MISSING.format(NAMES[ARCHIVE]), empty])
            self.type_path(session, ARCHIVE, str(self.folder))
            self.wait_for_boxes(session, "type the path of a folder", [str(self.folder), ""],
                [IS_FOLDER.format(NAMES[ARCHIVE]), empty])
            self.type_path(session, ARCHIVE, archive)
            self.wait_for_boxes(session, "type the path of the archive", [archive, ""], [empty])
            self.look(session, "type the path of the archive", (MAPPINGS,)).check()
            self.type_path(session, MAPPINGS, mappings)
            self.wait_for_boxes(session, "type the path of the mapping file", self.files, [])
            self.look(session, "type the path of the mapping file", ()).check()
            session.waits.wait_until("type both paths", f"{self.files} in the settings", kept_paths,
                lambda paths: paths == self.files, WAIT_SECONDS)

        with self.session() as session:
            self.open_setup_with_files(session)

    # The Tab key after a typed path goes on to the button of the next box, although the warning that lay between them
    # goes.
    @unittest.skipIf(sys.platform == MAC, "The Tab key of macOS leaves out the buttons in its first settings.")
    def test_the_tab_key_goes_on_from_a_typed_path(self) -> None:
        archive, _ = self.files
        step, next_button = "press Tab after a typed path", CHOOSE.format(NAMES[MAPPINGS])

        with self.new_user_session() as session:
            self.write_path(session, NAMES[ARCHIVE], archive)
            session.actions.press_keys(Key.TAB)
            self.wait_for_boxes(session, step, [archive, ""], [EMPTY.format(NAMES[MAPPINGS])])
            session.waits.wait_until(step, f"the button {next_button!r} with the keys",
                lambda: [control.name for control in Locators(session.read_controls()).focused()],
                lambda names: names == [next_button], WAIT_SECONDS)

    # A new user chooses each file in the dialog.
    def test_the_dialog_chooses_each_file(self) -> None:
        archive, _ = self.files

        with self.new_user_session() as session:
            self.choose(session, ARCHIVE, archive)
            self.wait_for_boxes(session, "choose the archive", [archive, ""], [EMPTY.format(NAMES[MAPPINGS])])

            # The dialog for an empty box starts in the folder of the other file.
            dialog = self.open_dialog(session, MAPPINGS)
            step = "choose the mapping file"
            self.wait_for_name(session, dialog, NAMES[MAPPINGS])
            dialog.choose(Path(self.files[MAPPINGS]))
            self.wait_for_close(session, step, dialog)
            self.wait_for_boxes(session, step, self.files, [])

    # After the user typed the path of a folder, the dialog opens in that folder and not in the one above it.
    def test_the_dialog_opens_in_a_typed_folder(self) -> None:
        with self.session() as session:
            self.open_setup_with_files(session)
            self.type_path(session, ARCHIVE, str(self.folder))
            session.waits.wait_until("type the path of a folder", f"{str(self.folder)!r} in the first box",
                lambda: text_boxes(session)[ARCHIVE].value, lambda value: value == str(self.folder), WAIT_SECONDS)
            dialog = self.open_dialog(session, ARCHIVE)
            self.wait_for_name(session, dialog, NAMES[ARCHIVE])
            self.cancel(session, dialog)

    # The dialog opens soon although the server of the present file does not answer.
    @unittest.skipUnless(sys.platform == WINDOWS, "Only Windows waits for the folder before it shows a dialog.")
    def test_the_dialog_does_not_wait_for_a_server(self) -> None:
        self.keep_archive(UNANSWERED_FILE)

        with self.session() as session:
            self.open_setup_with_files(session)
            started = self.clock.now()
            dialog = self.open_dialog(session, ARCHIVE)
            self.assertLess(self.clock.now() - started, SOON_SECONDS, "seconds until the dialog opened")
            self.cancel(session, dialog)

    # A dialog that stays open for long brings up no question about a restart, which would add an entry to the error
    # log. Escape then closes it and leaves the files as they were.
    def test_a_dialog_can_stay_open_and_be_canceled(self) -> None:
        with self.session() as session:
            self.open_setup_with_files(session)
            dialog = self.open_dialog(session, ARCHIVE)
            session.waits.hold("leave the dialog open", "the dialog open", dialog.is_open, bool, OPEN_SECONDS)
            self.cancel(session, dialog)
            self.wait_for_boxes(session, "cancel the dialog", self.files, [])

    # The dialog opens in the folder of the present file and shows the files of its type alone until the user switches
    # it to all files.
    @unittest.skipIf(sys.platform == MAC, "The dialog of macOS has no list with types of files.")
    def test_the_dialog_switches_to_all_files(self) -> None:
        with self.session() as session:
            self.open_setup_with_files(session)
            dialog = self.open_dialog(session, ARCHIVE)
            self.assertIsInstance(dialog, TypeListDialog)
            files = {*NAMES, OTHER_FILE}
            session.waits.wait_until("open the dialog", f"{NAMES[ARCHIVE]} alone of {files}",
                lambda: files & dialog.names(), lambda found: found == {NAMES[ARCHIVE]}, DIALOG_SECONDS)
            dialog.show_all_files(ARCHIVE_TYPE)
            session.waits.wait_until("switch to all files", f"{files}", lambda: files & dialog.names(),
                lambda found: found == files, DIALOG_SECONDS)
            self.choose_other_file(session, dialog)

    # The dialog of macOS lists every file, but takes a click on one of another type only after the user turned the
    # switch of Setup on. Its box for a path takes any file.
    @unittest.skipUnless(sys.platform == MAC, "The other systems have the switch in their dialogs.")
    def test_setup_switches_the_dialog_to_all_files(self) -> None:
        with self.session() as session:
            self.open_setup_with_files(session)
            dialog = self.open_dialog(session, ARCHIVE)
            self.pick_other_file(session, dialog)
            session.waits.hold(PICK_OTHER_FILE, "the dialog open", dialog.is_open, bool, HOLD_SECONDS)
            self.cancel(session, dialog)
            switch, *_ = Locators(session.read_controls()).named(ALL_FILES_SWITCH)
            session.actions.click(switch.bounds.center)
            dialog = self.open_dialog(session, ARCHIVE)
            self.choose_other_file(session, dialog)

    # A file that the user drops from another program goes into the box under the pointer, at each scale of the page. A
    # file beside the boxes changes nothing.
    def test_a_dropped_file_goes_into_the_box_under_the_pointer(self) -> None:
        self.check_drops_at_each_scale()

    # The same holds on a display with a larger scale.
    @unittest.skipUnless(sys.platform == WINDOWS, "Only the hosted machines with Windows have a larger scale.")
    def test_a_drop_finds_its_box_at_a_larger_scale_of_the_display(self) -> None:
        self.system.shrink_free_area(self.addCleanup)
        self.check_drops_at_each_scale()

    # The same holds at 150 percent, at which a drop that counts with 125 percent misses its box.
    @unittest.skipUnless(sys.platform == WINDOWS, "Only the hosted machines with Windows have a larger scale.")
    def test_a_drop_finds_its_box_at_150_percent(self) -> None:
        from desktop.windows_system import WindowsSystem

        WindowsSystem(self.clock).enlarge_display(self.addCleanup)

        with self.session() as session:
            steps = self.shared_steps(session)
            self.open_setup_with_files(session)
            self.check_drops(session, steps, "150 percent")

    # A start without one of the files opens Setup and keeps its path, so that the start after that finds the file when
    # it is there again, as on a drive that was not plugged in.
    def test_a_start_without_a_file_opens_setup(self) -> None:
        mappings = Path(self.files[MAPPINGS])
        content = mappings.read_bytes()
        mappings.unlink()

        with self.setup_session(self.files, [MISSING.format(NAMES[MAPPINGS])]):
            pass

        self.assertEqual(self.files, kept_paths())
        mappings.write_bytes(content)

        with self.session() as session:
            self.open_setup_with_files(session)

    # A start with the archive on a network drive that the system did not connect again opens Setup, says that the file
    # is missing and keeps its path.
    @unittest.skipUnless(sys.platform in GONE_DRIVE_FILES, "GONE_DRIVE_FILES holds no path of Linux.")
    def test_a_start_without_the_network_drive_opens_setup(self) -> None:
        self.keep_archive(GONE_DRIVE_FILES[sys.platform])

        with self.setup_session(self.files, [MISSING.format(NAMES[ARCHIVE])]):
            pass

        self.assertEqual(self.files, kept_paths())

    # A start with a file that the system does not let the app read opens Setup with a warning and a message about it.
    # The error log gets the error of the system.
    def test_a_start_with_an_unreadable_file_opens_setup(self) -> None:
        archive = Path(self.files[ARCHIVE])

        with self.system.unreadable(archive):
            self.assertRaises(PermissionError, archive.read_bytes)

            with self.setup_session(self.files, [UNREADABLE.format(NAMES[ARCHIVE])], NOT_READ.format(archive)):
                pass


# The controls of the role in the window, from the top.
def from_the_top(session: Session, role: Role) -> list[Control]:
    return sorted(controls(session, role), key=lambda control: control.bounds.top)


# The first tab.
def first_tab(session: Session) -> Control:
    return Locators(session.read_controls()).strip().tab(0)


# The text boxes of the two files, which carry their names. Setup can hold others.
def text_boxes(session: Session) -> list[Control]:
    return [control for control in from_the_top(session, Role.TEXT_BOX) if control.name in NAMES]


# The value of each box and the texts of the warnings beside them. No other button has a sentence as its name.
def read_boxes(session: Session) -> tuple[list[str], list[str]]:
    warnings = [button.name for button in from_the_top(session, Role.BUTTON) if button.name.endswith(".")]
    return [box.value for box in text_boxes(session)], warnings


# The paths of the two files in the settings, None for one that is not there.
def kept_paths() -> list[str | None]:
    kept = json.loads(settings_path().read_text(ENCODING)) if settings_path().exists() else {}
    return [kept.get(name) for name in FILE_NAMES]
