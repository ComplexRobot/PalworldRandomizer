from collections.abc import Iterable

from driver.driver_error import DriverError
from windows import win32


# The windows in words for a message: the class and the title of each, whether it shows and whether another window owns
# it.
def windows_in_words(handles: Iterable[int]) -> str:
    return ", ".join(map(_describe_window, handles)) or "none"


# The window to which the system sends the keys, in the same words with its program.
def key_window_in_words() -> str:
    handle = win32.key_window()
    return f"{_describe_window(handle)} of {_program_of(handle)}" if handle else "none"


# The window in the words of windows_in_words. It can be gone since it was found.
def _describe_window(handle: int) -> str:
    try:
        title = repr(win32.window_title(handle))
    except DriverError as error:
        title = f"without a readable title ({error})"

    shown = "visible" if win32.is_visible(handle) else "hidden"
    owned = "owned" if win32.is_owned(handle) else "not owned"
    return f"{win32.window_class(handle)} {title} ({shown}, {owned})"


# The name of the program that made the window, or why the system does not tell it.
def _program_of(handle: int) -> str:
    try:
        return win32.program_name(win32.window_process_id(handle))
    except DriverError as error:
        return f"an unknown program ({error})"
