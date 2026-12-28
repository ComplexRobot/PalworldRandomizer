# Contract tests of how the browser tests see which files a dialog offers, on fakes. They run on every system.
import io
import unittest
from collections.abc import Callable

from browsers.file_dialog import FileDialog
from browsers.file_filter import ARCHIVE, FILTERED_FILES, FIRST_FILE, OTHER_FILE, FileFilter
from browsers.keyed_file_filter import KeyedFileFilter
from browsers.listed_file_filter import ListedFileFilter
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from browsers.untaken_file_filter import UntakenFileFilter
from driver.control import Control
from driver.key import Key
from driver.rectangle import Rectangle
from driver.role import Role
from driver.session import Session
from driver.step_failure import StepFailure
from fakes.controls import content
from fakes.fake_target import FakeTarget
from fakes.page_messages import PageMessages

# The ending that the dialog offers.
ENDING = ".pak"


# A dialog on fakes in a folder with FIRST_FILE and FILTERED_FILES, which takes the keys and can be read as well. The
# file that it takes goes into the box of the page.
class _FakeDialog:
    # Makes a closed dialog that lists the files with ENDING alone until its switch, or lists all of them and refuses
    # the others when lists_all is set. A fault takes the filter or the switch away.
    def __init__(self, lists_all: bool, has_filter: bool = True, has_switch: bool = True) -> None:
        self.fake = FakeTarget()
        self._is_shown = False
        self.presses: list[Key] = []
        self._lists_all = lists_all
        self._has_filter = has_filter
        self._has_switch = has_switch
        self._reports = PageReports()
        self._messages = PageMessages()
        self.fake.input_device.press_key = self._press
        self.dialog = FileDialog(self.fake.input_device, self._reports, self.fake.window_reader, self.fake.clock)
        self._fill_box(FIRST_FILE)

    # Opens the dialog with its first file selected, which takes the focus from the page.
    def open(self) -> None:
        self._reports.receive(self._messages.next(ReportKind.FOCUS_LOST))
        self._show(True)
        self._row = 0
        self._shows_all = not self._has_filter
        self._is_in_types = False

    # Whether the dialog is open.
    def is_open(self) -> bool:
        return self._is_shown

    # The files that the dialog lists.
    def names(self) -> set[str]:
        return set(self._files(self._lists_all or self._shows_all))

    # Switches to all files, unless a fault took the switch away.
    def show_all_files(self, _: str) -> None:
        self._shows_all = self._shows_all or self._has_switch

    # Takes the file if the dialog offers it.
    def pick(self, name: str) -> None:
        if name in self._files(self._shows_all):
            self._take(name)

    # Closes the dialog without a file.
    def cancel(self) -> None:
        self._press(Key.ESCAPE)

    # The files of the folder, all of them or those with ENDING.
    def _files(self, are_all: bool) -> list[str]:
        return [name for name in (FIRST_FILE, *FILTERED_FILES) if are_all or name.endswith(ENDING)]

    # Reacts to the key as a dialog of GTK does.
    def _press(self, key: Key) -> None:
        self.presses.append(key)
        files = self._files(self._shows_all)

        if key == Key.TAB:
            self._is_in_types = not self._is_in_types
        elif key == Key.DOWN and self._is_in_types:
            self.show_all_files(ARCHIVE)
        elif key == Key.DOWN:
            self._row = min(self._row + 1, len(files) - 1)
        elif key == Key.ENTER:
            self._take(files[self._row])
        elif key == Key.ESCAPE:
            self._show(False)

    # Closes the dialog and puts the file into the box.
    def _take(self, name: str) -> None:
        self._show(False)
        self._fill_box(name)

    # Shows the dialog over the window of the browser, or takes it away.
    def _show(self, is_shown: bool) -> None:
        self._is_shown = is_shown
        self.fake.window_reader.set_foreground(not is_shown)

    # Has the box of the archive on the page hold the name.
    def _fill_box(self, name: str) -> None:
        self.fake.control_reader.root = content(Control(Role.TEXT_BOX, ARCHIVE, Rectangle(0, 0, 200, 24), name))


# The three ways to see what a dialog offers, on fakes.
class FileFilterTests(unittest.TestCase):
    # Each way with a dialog for it, which has the faults.
    def ways(self, **faults: bool) -> list[tuple[_FakeDialog, FileFilter]]:
        listed, keyed, untaken = (_FakeDialog(lists_all, **faults) for lists_all in (False, False, True))
        return [(listed, ListedFileFilter(listed, listed.dialog, listed.fake.clock)),
            (keyed, KeyedFileFilter(keyed.dialog, keyed.fake.clock)),
            (untaken, UntakenFileFilter(untaken, untaken.dialog, untaken.fake.clock))]

    # Runs the check in a session that closes the dialog at its end, as the check of a real browser does.
    def check(self, shown: _FakeDialog, file_filter: FileFilter) -> str:
        with Session("the filter", shown.fake.target, shown.fake.clock, io.StringIO()) as session:
            session.defer(file_filter.close)
            return file_filter.check(session, shown.open)

    # Runs the test for each way with a dialog that has the faults.
    def for_each(self, test: Callable[[_FakeDialog, FileFilter], None], **faults: bool) -> None:
        for shown, file_filter in self.ways(**faults):
            with self.subTest(type(file_filter).__name__):
                test(shown, file_filter)
                self.assertFalse(shown.is_open())

    # A dialog with a filter passes, and is closed at the end.
    def test_a_dialog_with_a_filter_passes(self) -> None:
        self.for_each(lambda shown, file_filter: self.assertIn(OTHER_FILE, self.check(shown, file_filter)))

    # A fault: the dialog offers every file. The check fails with the name of the other file, and the dialog is closed.
    def test_a_dialog_without_a_filter_fails(self) -> None:
        # Requires the failure to name the file.
        def test(shown: _FakeDialog, file_filter: FileFilter) -> None:
            with self.assertRaisesRegex(StepFailure, OTHER_FILE):
                self.check(shown, file_filter)

        self.for_each(test, has_filter=False)

    # A fault: the switch to all files changes nothing. The check fails where the dialog has a switch.
    def test_a_dialog_without_its_switch_fails(self) -> None:
        for shown, file_filter in self.ways(has_switch=False)[:2]:
            with self.subTest(type(file_filter).__name__), self.assertRaisesRegex(StepFailure, OTHER_FILE):
                self.check(shown, file_filter)

    # Without an open dialog, its end presses no key, which would go to the page.
    def test_a_closed_dialog_gets_no_key(self) -> None:
        for shown, file_filter in self.ways():
            file_filter.close()
            self.assertEqual([], shown.presses)
