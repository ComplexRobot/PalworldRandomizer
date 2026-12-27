# Contract tests of the use of a browser's file dialog, with a fake window, fake reports of the page and fake input. On
# Windows, the box for the name of the file is a fake too, and so are the calls of the system that find a dialog.
import sys
import unittest
from dataclasses import replace
from math import inf
from pathlib import Path
from unittest import mock

from browsers.file_dialog import DIALOG_SECONDS, FileDialog
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from driver.control import Control
from driver.input_actions import InputActions
from driver.key import Key
from driver.rectangle import Rectangle
from driver.role import Role
from driver.step_failure import StepFailure
from driver.systems import LINUX, MAC, WINDOWS
from fakes.controls import content
from fakes.fake_target import FakeTarget
from fakes.page_messages import PageMessages
from windows.path_box import PathBox
from windows.windows_browser_file_dialog import WindowsBrowserFileDialog

FILE = Path("Pal-Windows.pak")

# The input that has a dialog take the text of its box, and the input that pastes a text.
ENTER = ["press Enter", "release Enter"]
PASTE = ["press Control", "press v", "release v", "release Control"]

# The seconds after which a slow dialog of Windows gives the keys to its box, which is longer than a fixed pause of the
# step could be.
SLOW_SECONDS = DIALOG_SECONDS / 2

# The handles of the browser's window and another one, of a dialog of each, and of a hidden dialog and a pop-up of the
# browser's window.
BROWSER_WINDOW, OTHER_WINDOW, DIALOG, OTHER_DIALOG, HIDDEN_DIALOG, POP_UP = range(1, 7)


# The input that the step sent on the fakes.
def inputs_of(fake: FakeTarget) -> list[str]:
    return [event for event in fake.events if event != "read window"]


# The dialog on fakes.
class FileDialogTests(unittest.TestCase):
    # Builds a dialog that closes at the release of the Enter key, for a page that lost the focus once before.
    def setUp(self) -> None:
        self.fake = FakeTarget()
        self.reports = PageReports()
        self.messages = PageMessages()
        self.release_key = self.fake.input_device.release_key
        self.fake.input_device.release_key = self.release
        self.dialog = FileDialog(self.fake.input_device, self.reports, self.fake.window_reader, self.fake.clock)
        self.open()
        self.show_dialog(False)

    # Opens the dialog, which takes the focus from the page.
    def open(self) -> None:
        self.reports.receive(self.messages.next(ReportKind.FOCUS_LOST))
        self.show_dialog(True)

    # Puts the dialog over the window of the browser, or takes it away.
    def show_dialog(self, is_open: bool) -> None:
        self.fake.window_reader.state = replace(self.fake.window_reader.state, foreground=not is_open)

    # Notes the release, and closes the dialog at that of the Enter key.
    def release(self, key: Key | str) -> None:
        self.release_key(key)

        if key == Key.ENTER:
            self.show_dialog(False)

    # The path and Enter go to an open dialog, on macOS after the keys that ask for a path and with a second Enter.
    def test_the_path_goes_to_the_open_dialog(self) -> None:
        path_keys = ["press Command", "press Shift", "press g", "release g", "release Shift", "release Command"]
        expected = {LINUX: [f"type {FILE}", *ENTER], MAC: [*path_keys, f"type {FILE}", *ENTER, *ENTER]}

        for system, inputs in expected.items():
            with self.subTest(system), mock.patch("sys.platform", system):
                self.fake.events.clear()
                self.dialog.choose(FILE, self.open)
                self.assertEqual(inputs, inputs_of(self.fake))

    # A fault: no dialog opens. The step fails and sends no key, which would go to the page.
    def test_a_dialog_that_does_not_open_gets_no_keys(self) -> None:
        with self.assertRaisesRegex(StepFailure, f"open the file dialog: .* within {DIALOG_SECONDS} seconds"):
            self.dialog.choose(FILE, lambda: None)

        self.assertEqual([], inputs_of(self.fake))

    # A fault: the dialog stays open after Enter, as for a file that it does not find. The step fails.
    def test_a_dialog_that_stays_open_fails(self) -> None:
        self.fake.input_device.release_key = self.release_key

        with self.assertRaisesRegex(StepFailure, f"choose {FILE} in the file dialog: "):
            self.dialog.choose(FILE, self.open)


# A box for the name of the file in a dialog of Windows that is not open yet, on fakes. The window of the browser counts
# as the one in the foreground all the time, as Windows says of a window with an open dialog.
class FakePathBox:
    # Makes a box that has the keys as soon as the dialog is open, and a dialog that Enter closes.
    def __init__(self) -> None:
        self.fake = FakeTarget()
        self.is_open = False
        self.text = ""
        self.keys_at = 0.0
        self.pasted = str(FILE)
        self.closes = True
        self._press_key = self.fake.input_device.press_key
        self.fake.input_device.press_key = self._press
        self.box = PathBox(self.read, InputActions(self.fake.input_device, self.fake.window_reader), self.fake.clock)

    # The box with its text, None while no dialog is open.
    def read(self) -> Control | None:
        box = Control(Role.OTHER, self.text, Rectangle(0, 0, 200, 24), focused=self._has_keys())
        return box if self.is_open else None

    # Whether the box of the open dialog has the keys.
    def _has_keys(self) -> bool:
        return self.is_open and self.fake.clock.now() >= self.keys_at

    # Notes the press. A box with the keys takes the pasted text, and Enter then closes the dialog.
    def _press(self, key: Key | str) -> None:
        self._press_key(key)

        if key == "v" and self._has_keys():
            self.text = self.pasted

        if key == Key.ENTER and self._has_keys():
            self.is_open = not self.closes


# The dialog of Windows that a browser opens, on fakes.
class WindowsBrowserFileDialogTests(unittest.TestCase):
    # Builds the dialog for a page that has the focus.
    def setUp(self) -> None:
        self.reports = PageReports()
        self.messages = PageMessages()
        self.shown = FakePathBox()
        self.fake = self.shown.fake
        self.dialog = WindowsBrowserFileDialog(self.shown.box, self.fake.input_device, self.reports,
            self.fake.window_reader, self.fake.clock)
        self.run_command = self.enterContext(mock.patch("windows.path_box.run_command"))

    # Opens the dialog, which takes the focus from the page.
    def open(self) -> None:
        self.reports.receive(self.messages.next(ReportKind.FOCUS_LOST))
        self.shown.is_open = True

    # Fails unless the choice of the file fails with a message that the pattern finds.
    def assert_fails(self, pattern: str) -> None:
        with self.assertRaisesRegex(StepFailure, pattern):
            self.dialog.choose(FILE, self.open)

    # The path goes to the box over the clipboard, also when the box gets the keys late.
    def test_the_path_is_pasted_once_the_box_has_the_keys(self) -> None:
        for seconds in (0, SLOW_SECONDS):
            with self.subTest(seconds=seconds):
                self.fake.events.clear()
                self.shown.text = ""
                self.shown.keys_at = self.fake.clock.now() + seconds

                self.dialog.choose(FILE, self.open)

                self.assertIn(f"Set-Clipboard -Value '{FILE}'", self.run_command.call_args.args[0])
                self.assertEqual([*PASTE, *ENTER], inputs_of(self.fake))
                self.assertEqual((str(FILE), False), (self.shown.text, self.shown.is_open))

    # A fault: the box never gets the keys. The step fails with the box and sends no key.
    def test_a_box_without_the_keys_gets_no_path(self) -> None:
        self.shown.keys_at = inf

        self.assert_fails("^open the file dialog: .*focused=False")

        self.assertEqual([], inputs_of(self.fake))

    # Faults: nothing of the path arrives, or its last letters are missing. The step fails with what the box holds and
    # does not press Enter.
    def test_a_path_that_does_not_arrive_whole_fails(self) -> None:
        for text in ("", str(FILE)[:-2]):
            with self.subTest(text):
                self.fake.events.clear()
                self.shown.pasted = text

                self.assert_fails(f"^enter {FILE} in the file dialog: .*last observed .*name='{text}'")

                self.assertEqual(PASTE, inputs_of(self.fake))

    # A fault: the dialog stays open after Enter. The step fails with the box, although the window of the browser counts
    # as the one in the foreground.
    def test_an_open_dialog_does_not_count_as_closed(self) -> None:
        self.shown.closes = False

        self.assert_fails(f"^choose {FILE} in the file dialog: expected no open dialog .*name='{FILE}'")

        self.assertTrue(self.fake.window_reader.state.foreground)


# How the driver finds a dialog of Windows and its box, on stand-ins for the calls of the system.
@unittest.skipUnless(sys.platform == WINDOWS, "the module of the calls loads the libraries of Windows")
class WindowsFileDialogTests(unittest.TestCase):
    # Builds the dialog of BROWSER_WINDOW on fakes, among windows of which none is that dialog.
    def setUp(self) -> None:
        from windows import win32
        from windows.windows_file_dialog import WindowsFileDialog
        from windows.windows_messages import DIALOG_CLASS

        owners = {DIALOG: BROWSER_WINDOW, OTHER_DIALOG: OTHER_WINDOW, HIDDEN_DIALOG: BROWSER_WINDOW,
            POP_UP: BROWSER_WINDOW}
        self.windows = [BROWSER_WINDOW, OTHER_WINDOW, OTHER_DIALOG, HIDDEN_DIALOG, POP_UP]
        self.enterContext(mock.patch.multiple(win32, top_level_windows=lambda: self.windows,
            owner_of=lambda handle: owners.get(handle, 0), is_visible=lambda handle: handle != HIDDEN_DIALOG,
            window_class=lambda handle: "Other" if handle == POP_UP else DIALOG_CLASS))
        self.run_command = self.enterContext(mock.patch("windows.path_box.run_command"))
        self.fake = FakeTarget()
        self.dialog = WindowsFileDialog(lambda handle: win32.owner_of(handle) == BROWSER_WINDOW,
            self.fake.input_device, self.fake.clock)

    # Opens the dialog, whose box has the keys and holds the text. Windows gives the box a holder with that state.
    def open(self, text: str) -> None:
        area = Rectangle(0, 0, 200, 24)
        holder = Control(Role.OTHER, text, area, focused=True, children=(Control(Role.COMBO_BOX, "File name:", area),))
        types = Control(Role.COMBO_BOX, "Files of type:", area)
        self.windows.append(DIALOG)
        self.enterContext(mock.patch.object(self.dialog, "read_controls", lambda: content(holder, types)))

    # The dialog is the one that the window owns, whatever process opened it, and no other window.
    def test_the_dialog_is_the_one_that_the_window_owns(self) -> None:
        self.assertFalse(self.dialog.is_open())
        self.open("")
        self.assertTrue(self.dialog.is_open())

    # The path goes to the box over the clipboard, and Enter follows once the box holds it.
    def test_the_dialog_takes_a_whole_path(self) -> None:
        self.open(str(FILE))

        self.dialog.choose(FILE)

        self.assertIn(f"Set-Clipboard -Value '{FILE}'", self.run_command.call_args.args[0])
        self.assertEqual([*PASTE, *ENTER], inputs_of(self.fake))

    # A fault: the box holds only the start of the path. The step fails with that text and does not press Enter.
    def test_the_dialog_does_not_take_a_part_of_a_path(self) -> None:
        self.open("Pal")

        with self.assertRaisesRegex(StepFailure, f"^enter {FILE} in the file dialog: .*last observed .*name='Pal'"):
            self.dialog.choose(FILE)

        self.assertEqual(PASTE, inputs_of(self.fake))
