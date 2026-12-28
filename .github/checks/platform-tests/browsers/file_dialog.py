import sys
from collections.abc import Callable
from pathlib import Path

from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.input_device import InputDevice
from driver.key import Key
from driver.limits import DIALOG_SECONDS
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until
from driver.systems import MAC
from driver.window_reader import WindowReader

# The seconds that an open dialog gets until its text box takes the keys, which this step does not read.
READY_SECONDS = 3

# The keys with which a dialog of macOS asks for a path.
PATH_KEYS = (Key.COMMAND, Key.SHIFT, "g")


# The dialog of the system in which the user of a browser chooses a file. The page loses the focus to it.
class FileDialog:
    # Sends the keys through the device, which must also reach the dialog, learns from the reports that the page lost
    # the focus, reads the browser's window and waits on the clock.
    def __init__(self, device: InputDevice, reports: PageReports, window_reader: WindowReader, clock: Clock) -> None:
        self._device = device
        self._reports = reports
        self._window_reader = window_reader
        self._clock = clock

    # Has the function open the dialog, enters the path of the file and waits until the dialog has closed. Fails the
    # step when the dialog does not open or close in time.
    def choose(self, file: Path, open_dialog: Callable[[], None]) -> None:
        self.open(open_dialog)
        self._enter(file)
        self._wait_for_close(file)

    # Has the function open the dialog and waits until the page has lost the focus to it.
    def open(self, open_dialog: Callable[[], None]) -> None:
        losses = self.focus_losses()
        open_dialog()
        self._wait_until("open the file dialog", "a page without the focus", lambda: self.focus_losses() > losses)

    # How often the page has lost the focus, as it does to each dialog.
    def focus_losses(self) -> int:
        return sum(report.kind == ReportKind.FOCUS_LOST for report in self._reports.all())

    # Enters the path of the file into the text box of the dialog, which the page has lost the focus to, and has the
    # dialog take it.
    def _enter(self, file: Path) -> None:
        self._clock.sleep(READY_SECONDS)

        if sys.platform == MAC:
            self.press(*PATH_KEYS)
            self._clock.sleep(READY_SECONDS)

        self._device.type_text(str(file))
        self._clock.sleep(READY_SECONDS)
        self.press(Key.ENTER)

        if sys.platform == MAC:
            self._clock.sleep(READY_SECONDS)
            self.press(Key.ENTER)

    # Waits until the dialog has closed.
    def _wait_for_close(self, file: Path) -> None:
        self.wait_until_alone(f"choose {file} in the file dialog")

    # Waits until the browser has no window but that of the page again, in the step.
    def wait_until_alone(self, step: str) -> None:
        self._wait_until(step, "the window of the browser alone in the foreground", self.is_alone)

    # Presses the keys in order and releases them in reverse order.
    def press(self, *keys: Key | str) -> None:
        for key in keys:
            self._device.press_key(key)

        for key in reversed(keys):
            self._device.release_key(key)

    # Waits until the state has come about.
    def _wait_until(self, step: str, expected: str, has_come: Callable[[], bool]) -> None:
        wait_until(self._clock, step, expected, has_come, lambda came: came, DIALOG_SECONDS)

    # Whether the browser has no window but that of the page, which has the keys. Its reader fails for a second window,
    # as a dialog is on Linux.
    def is_alone(self) -> bool:
        try:
            return self._window_reader.read_window().foreground
        except (DriverError, StepFailure):
            return False
