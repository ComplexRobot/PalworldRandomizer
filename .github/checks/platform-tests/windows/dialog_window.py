from collections.abc import Callable

from driver.step_failure import StepFailure
from windows import win32
from windows.windows_messages import DIALOG_CLASS


# The window of the one dialog of Windows that an app shows.
class DialogWindow:
    # Finds the dialog among the windows whose handles belongs takes.
    def __init__(self, belongs: Callable[[int], bool]) -> None:
        self._belongs = belongs

    # Whether one of the windows is a visible dialog.
    def is_open(self) -> bool:
        return self._handles() != []

    # The handle of the window. Fails the step when no dialog is open or several are.
    def handle(self) -> int:
        handles = self._handles()

        if len(handles) != 1:
            raise StepFailure("find the dialog", "one dialog of the app", f"{len(handles)}")

        return handles[0]

    # The windows that belongs takes, also those that do not show.
    def candidates(self) -> list[int]:
        return [handle for handle in win32.top_level_windows() if self._belongs(handle)]

    # The windows of the visible dialogs that another window owns and belongs takes.
    def _handles(self) -> list[int]:
        return [handle for handle in win32.top_level_windows() if win32.is_visible(handle)
            and win32.window_class(handle) == DIALOG_CLASS and win32.is_owned(handle) and self._belongs(handle)]
