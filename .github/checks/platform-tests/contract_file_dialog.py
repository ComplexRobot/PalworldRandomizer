# Contract tests of the dialog in which the user of a browser chooses a file, on fakes. They run on every system.
import unittest
from unittest import mock

from browsers.file_dialog import FileDialog
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from driver.key import Key
from driver.limits import DIALOG_SECONDS
from driver.step_failure import StepFailure
from driver.systems import LINUX, MAC
from fakes.dialog_input import ENTER, FILE
from fakes.fake_target import FakeTarget
from fakes.page_messages import PageMessages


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
        self.fake.window_reader.set_foreground(not is_open)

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
                self.assertEqual(inputs, self.fake.inputs())

    # A fault: no dialog opens. The step fails and sends no key, which would go to the page.
    def test_a_dialog_that_does_not_open_gets_no_keys(self) -> None:
        with self.assertRaisesRegex(StepFailure, f"open the file dialog: .* within {DIALOG_SECONDS} seconds"):
            self.dialog.choose(FILE, lambda: None)

        self.assertEqual([], self.fake.inputs())

    # A fault: the dialog stays open after Enter, as for a file that it does not find. The step fails.
    def test_a_dialog_that_stays_open_fails(self) -> None:
        self.fake.input_device.release_key = self.release_key

        with self.assertRaisesRegex(StepFailure, f"choose {FILE} in the file dialog: "):
            self.dialog.choose(FILE, self.open)
