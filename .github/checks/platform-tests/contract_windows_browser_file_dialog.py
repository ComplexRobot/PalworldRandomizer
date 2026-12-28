# Contract tests of the dialog of Windows in which the user of a browser chooses a file, on fakes. They run on every
# system.
import unittest
from functools import partial
from math import inf
from unittest import mock

from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from driver.control import Control
from driver.input_actions import InputActions
from driver.key import Key
from driver.limits import DIALOG_SECONDS
from driver.role import Role
from driver.step_failure import StepFailure
from fakes.dialog_input import BOX_AREA, COPY_COMMAND, ENTER, FILE, PASTE
from fakes.fake_target import FakeTarget
from fakes.page_messages import PageMessages
from windows.path_box import PathBox
from windows.windows_browser_file_dialog import WindowsBrowserFileDialog

# The seconds after which a slow dialog of Windows gives the keys to its box, which is longer than a fixed pause of the
# step could be.
SLOW_SECONDS = DIALOG_SECONDS / 2


# A dialog of Windows that is not open yet, with a box for the name of the file, on fakes. The window of the browser
# counts as the one in the foreground all the time, as Windows says of a window with an open dialog.
class _FakeWindowsDialog:
    # Makes a dialog whose box has the keys as soon as it is open, and which Enter closes.
    def __init__(self) -> None:
        self.fake = FakeTarget()
        self.is_open = False
        self.text = ""
        self.keys_at = 0.0
        self.pasted = str(FILE)
        self.closes = True
        self._press_key = self.fake.input_device.press_key
        self.fake.input_device.press_key = self._press
        self.box = PathBox(self.read, self.fake.clock)
        self.actions = InputActions(self.fake.input_device, self.fake.window_reader)

    # The box with its text, None while no dialog is open.
    def read(self) -> Control | None:
        box = Control(Role.OTHER, self.text, BOX_AREA, focused=self._has_keys())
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
        self.shown = _FakeWindowsDialog()
        self.fake = self.shown.fake
        self.dialog = WindowsBrowserFileDialog(partial(self.shown.box.enter, actions=self.shown.actions),
            self.shown.box.wait_for_close, self.fake.input_device, self.reports, self.fake.window_reader,
            self.fake.clock)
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

                self.assertIn(COPY_COMMAND, self.run_command.call_args.args[0])
                self.assertEqual([*PASTE, *ENTER], self.fake.inputs())
                self.assertEqual((str(FILE), False), (self.shown.text, self.shown.is_open))

    # A fault: the box never gets the keys. The step fails with the box and sends no key.
    def test_a_box_without_the_keys_gets_no_path(self) -> None:
        self.shown.keys_at = inf

        self.assert_fails("^open the file dialog: .*focused=False")

        self.assertEqual([], self.fake.inputs())

    # Faults: nothing of the path arrives, or its last letters are missing. The step fails with what the box holds and
    # does not press Enter.
    def test_a_path_that_does_not_arrive_whole_fails(self) -> None:
        for text in ("", str(FILE)[:-2]):
            with self.subTest(text):
                self.fake.events.clear()
                self.shown.pasted = text

                self.assert_fails(f"^enter {FILE} in the file dialog: .*last observed .*name='{text}'")

                self.assertEqual(PASTE, self.fake.inputs())

    # A fault: the dialog stays open after Enter. The step fails with the box, although the window of the browser counts
    # as the one in the foreground.
    def test_an_open_dialog_does_not_count_as_closed(self) -> None:
        self.shown.closes = False

        self.assert_fails(f"^choose {FILE} in the file dialog: expected no open dialog .*name='{FILE}'")

        self.assertTrue(self.fake.window_reader.state.foreground)
