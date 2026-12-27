from collections.abc import Callable
from pathlib import Path

from driver.clock import Clock
from driver.commands import run_command
from driver.control import Control
from driver.input_actions import InputActions
from driver.key import Key
from driver.synchronizer import wait_until
from windows.powershell import POWERSHELL

# The seconds for a dialog to open or to close, and for its box to take a path.
DIALOG_SECONDS = 20

# The seconds between the path and Enter. Firefox ignores an Enter in the first half second after its dialog has filled
# the list of files.
GUARD_SECONDS = 3


# The box for the name of the file in a file dialog of Windows, by which the steps know when the dialog takes the keys,
# what has arrived in it and when it has closed.
class PathBox:
    # Reads the box, whose name is its text, with read, which gives None while no dialog is open. Sends the keys through
    # the actions and waits on the clock.
    def __init__(self, read: Callable[[], Control | None], actions: InputActions, clock: Clock) -> None:
        self._read = read
        self._actions = actions
        self._clock = clock

    # Puts the path into the box once that has the keys, and presses Enter once the box holds all of it. Pastes the
    # path in one piece, because the dialog completes a path while the user types it, which can garble one that comes
    # fast.
    def enter(self, path: Path) -> None:
        text = str(path)
        quoted = text.replace("'", "''")
        run_command([*POWERSHELL, f"Set-Clipboard -Value '{quoted}'"], DIALOG_SECONDS)
        self._wait("open the file dialog", "a box for the name with the keys",
            lambda box: box is not None and box.focused)
        self._actions.press_keys(Key.CONTROL, "v")
        self._wait(f"enter {text} in the file dialog", f"a box for the name with {text!r}",
            lambda box: box is not None and box.name == text)
        self._clock.sleep(GUARD_SECONDS)
        self._actions.press_keys(Key.ENTER)

    # Waits until no dialog is open after the choice of the file at the path.
    def wait_for_close(self, path: Path) -> None:
        self._wait(f"choose {path} in the file dialog", "no open dialog", lambda box: box is None)

    # Waits until accept takes the box.
    def _wait(self, step: str, expected: str, accept: Callable[[Control | None], bool]) -> None:
        wait_until(self._clock, step, expected, self._read, accept, DIALOG_SECONDS)
