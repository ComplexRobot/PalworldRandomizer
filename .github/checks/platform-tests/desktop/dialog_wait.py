from typing import TextIO

from desktop.file_dialog import FileDialog
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.limits import DIALOG_SECONDS
from driver.step_failure import StepFailure
from driver.synchronizer import Synchronizer
from driver.transient_error import TransientError

# The seconds after a failed wait in which the dialog can still become ready by itself. That changes only what the log
# says, and never the failure.
LATE_SECONDS = 5

# What the wait expects.
READY = "a dialog of the app's window with the keys"


# The one wait for a dialog of the app after the click that opens it. It tells a dialog that did not come from one
# without the keys, and prints how long the dialog took for each.
class DialogWait:
    # Counts the seconds from now, right after the click, and prints to the output.
    def __init__(self, dialog: FileDialog, waits: Synchronizer, clock: Clock, output: TextIO) -> None:
        self._dialog = dialog
        self._waits = waits
        self._clock = clock
        self._output = output
        self._clicked = clock.now()
        self._came: float | None = None

    # Waits until the dialog is open and has the keys. After DIALOG_SECONDS without that, fails the step with the part
    # that is missing, once the log says whether the dialog became ready in the next LATE_SECONDS.
    def wait(self, step: str) -> None:
        try:
            self._wait_until_ready(step, DIALOG_SECONDS)
        except StepFailure:
            self._look_again(step)
            raise

        self._print_ready("Ready in time")

    # Waits as wait does for at most the seconds.
    def _wait_until_ready(self, step: str, limit_seconds: float) -> None:
        self._waits.wait_until(step, READY, self._require_ready, lambda _: True, limit_seconds)

    # Prints whether the dialog became ready after the failure. An error of this look must not hide the failure.
    def _look_again(self, step: str) -> None:
        try:
            self._wait_until_ready(step, LATE_SECONDS)
        except (DriverError, StepFailure) as error:
            self._print(f"Still not ready {self._seconds():.2f} s after the click: the dialog {self._coming()}. "
                f"{error}")
        else:
            self._print_ready("Ready by itself after the failure")

    # Fails with the part that is missing when the dialog is not open or does not have the keys, and notes when it came.
    def _require_ready(self) -> None:
        if not self._dialog.is_open():
            raise _missing("no dialog", self._dialog.describe_windows())

        if self._came is None:
            self._came = self._seconds()

        try:
            has_keys = self._dialog.read_window().foreground
        except (StepFailure, TransientError) as unreadable:
            raise _missing("an open dialog whose keys could not be read", f"{unreadable}") from unreadable

        if not has_keys:
            raise _missing("an open dialog without the keys", self._dialog.describe_key_window())

    # The seconds since the click.
    def _seconds(self) -> float:
        return self._clock.now() - self._clicked

    # When the dialog came, in words.
    def _coming(self) -> str:
        return "did not come" if self._came is None else f"came {self._came:.2f} s after the click"

    # Prints the times of the dialog, which has the keys now, after the words that say when that was.
    def _print_ready(self, when: str) -> None:
        self._print(f"{when}: the dialog {self._coming()} and had the keys {self._seconds():.2f} s after it.")

    # Prints the line at once.
    def _print(self, line: str) -> None:
        print(line, file=self._output, flush=True)


# The failure of a look at the dialog, whose observed state is the part that is missing with its details, if any.
def _missing(part: str, details: str) -> StepFailure:
    return StepFailure("look at the dialog", READY, f"{part}; {details}" if details else part)
