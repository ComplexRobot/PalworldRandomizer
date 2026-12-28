# Contract tests of the wait for a dialog of the desktop app, on fakes. They run on every system.
import io
import unittest
from dataclasses import replace
from unittest import mock

from desktop.dialog_wait import LATE_SECONDS, DialogWait
from desktop.file_dialog import FileDialog
from driver.driver_error import DriverError
from driver.limits import DIALOG_SECONDS
from driver.step_failure import StepFailure
from driver.synchronizer import Synchronizer
from driver.transient_error import TransientError
from driver.window_state import WindowState
from fakes.fake_target import FakeTarget

STEP = "click the button"

# What the system says about the windows of the app and about the one with the keys.
WINDOWS = "the windows of the app"
KEY_WINDOW = "the window with the keys"

# A moment that no wait reaches, and the start of the failure of each wait.
NEVER = 1000
FAILURE = (f"^{STEP}: expected a dialog of the app's window with the keys within {DIALOG_SECONDS} seconds; "
    "last observed ")


# The wait for a dialog that comes and gets the keys at given seconds after the click.
class DialogWaitTests(unittest.TestCase):
    # Builds a running app whose dialog does not come.
    def setUp(self) -> None:
        self.fake = FakeTarget()
        self.fake.app.running = True
        self.output = io.StringIO()
        self.comes = self.gets_keys = NEVER
        self.unreadable: DriverError | None = None
        self.dialog = mock.Mock(spec=FileDialog, is_open=lambda: self.fake.clock.now() >= self.comes,
            read_window=self.read_window)
        self.dialog.describe_windows.return_value = WINDOWS
        self.dialog.describe_key_window.return_value = KEY_WINDOW

    # The state of the dialog, or the error that takes its place.
    def read_window(self) -> WindowState:
        if self.unreadable is not None:
            raise self.unreadable

        return replace(self.fake.window_reader.state, foreground=self.fake.clock.now() >= self.gets_keys)

    # Waits for the dialog.
    def wait(self) -> None:
        waits = Synchronizer(self.fake.clock, self.fake.app)
        DialogWait(self.dialog, waits, self.fake.clock, self.output).wait(STEP)

    # Checks that the wait fails with the observed state and prints the line, each a pattern.
    def check_failure(self, observed: str, line: str) -> None:
        with self.assertRaisesRegex(StepFailure, f"{FAILURE}{observed}$"):
            self.wait()

        self.assertRegex(self.output.getvalue(), f"^{line}\n$")

    # A dialog in time passes, and the log tells when it came and when it had the keys.
    def test_a_dialog_in_time_passes_with_its_times(self) -> None:
        self.comes, self.gets_keys = 2, 3
        self.wait()
        self.assertRegex(self.output.getvalue(),
            r"^Ready in time: the dialog came 2\.0\d s after the click and had the keys 3\.0\d s after it\.\n$")

    # A fault: the dialog comes after the limit. The step fails with the windows of the app, and the log tells that the
    # dialog came by itself.
    def test_a_late_dialog_fails_with_the_windows_of_the_app(self) -> None:
        self.comes = self.gets_keys = DIALOG_SECONDS + 1
        self.check_failure(f"no dialog; {WINDOWS}", r"Ready by itself after the failure: the dialog came 21\.0\d s "
            r"after the click and had the keys 21\.0\d s after it\.")

    # A fault: another window has the keys until after the limit. The step fails with that window, and the log tells
    # that the dialog got the keys by itself.
    def test_a_dialog_without_the_keys_fails_with_the_window_that_has_them(self) -> None:
        self.comes, self.gets_keys = 2, DIALOG_SECONDS + 1
        self.check_failure(f"an open dialog without the keys; {KEY_WINDOW}", "Ready by itself after the failure: the "
            r"dialog came 2\.0\d s after the click and had the keys 21\.0\d s after it\.")

    # A fault: the dialog does not come, or does not get the keys. The log tells so, with the state at the end.
    def test_a_dialog_that_stays_away_or_without_the_keys_is_in_the_log(self) -> None:
        for comes, coming, observed in ((NEVER, "did not come", f"no dialog; {WINDOWS}"),
            (2, r"came 2\.0\d s after the click", f"an open dialog without the keys; {KEY_WINDOW}")):
            with self.subTest(coming):
                self.setUp()
                self.comes = comes
                self.check_failure(observed, rf"Still not ready 25\.\d\d s after the click: the dialog {coming}\. "
                    f"{STEP}: .* within {LATE_SECONDS} seconds; last observed {observed}")

    # The system tells nothing about the windows. The failure still tells which part is missing.
    def test_a_system_without_words_for_the_windows_tells_the_missing_part(self) -> None:
        self.dialog.describe_windows.return_value = ""
        self.check_failure("no dialog", "Still not ready .* last observed no dialog")

    # A fault: the controls of the open dialog cannot be read. The step fails with the error of the read.
    def test_an_open_dialog_that_cannot_be_read_fails_with_the_error(self) -> None:
        self.comes, self.unreadable = 2, TransientError("no answer")
        observed = "an open dialog whose keys could not be read; no answer"
        self.check_failure(observed, f"Still not ready .* last observed {observed}")

    # A fault: the look after the failure ends with an error of the driver. The step fails as without it.
    def test_an_error_after_the_failure_does_not_hide_the_failure(self) -> None:
        self.comes, self.unreadable = DIALOG_SECONDS + 1, DriverError("a broken driver")
        self.check_failure(f"no dialog; {WINDOWS}", "Still not ready .* a broken driver")
