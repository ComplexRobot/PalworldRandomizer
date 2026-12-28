from collections.abc import Callable
from pathlib import Path

from driver.key import Key

# The keys with which a dialog of macOS asks for a path.
PATH_KEYS = (Key.COMMAND, Key.SHIFT, "g")


# Has the open dialog of macOS take the path as the chosen file: opens its box for a path, types the path, and presses
# Enter once to go to the file and once more to take it. Sends the input through press_keys and type_text, and calls
# pause after each step but the last, because the dialog needs a moment for it.
def enter_path(path: Path, press_keys: Callable[..., None], type_text: Callable[[str], None],
    pause: Callable[[], None]) -> None:
    press_keys(*PATH_KEYS)
    pause()
    type_text(str(path))
    pause()
    press_keys(Key.ENTER)
    pause()
    press_keys(Key.ENTER)
