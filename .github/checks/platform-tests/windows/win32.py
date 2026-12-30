import ctypes
from ctypes import wintypes

from driver.c_calls import declare
from driver.driver_error import DriverError

_user32 = ctypes.WinDLL("user32", use_last_error=True)

OWNER = 4
CLASS_NAME_LENGTH = 256
CLOSE = 0x0010

_WINDOW_CALLBACK = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

_enum_windows = declare(_user32.EnumWindows, wintypes.BOOL, _WINDOW_CALLBACK, wintypes.LPARAM)
_get_window_thread_process_id = declare(_user32.GetWindowThreadProcessId, wintypes.DWORD, wintypes.HWND,
    ctypes.c_void_p)
_is_window_visible = declare(_user32.IsWindowVisible, wintypes.BOOL, wintypes.HWND)
_get_window = declare(_user32.GetWindow, wintypes.HWND, wintypes.HWND, wintypes.UINT)
_get_class_name = declare(_user32.GetClassNameW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
_post_message = declare(_user32.PostMessageW, wintypes.BOOL, wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
    wintypes.LPARAM)


# The DriverError for the failed call, with the system's last error.
def _fail(call: str) -> DriverError:
    return DriverError(f"{call} failed: {ctypes.FormatError(ctypes.get_last_error()).strip()}")


# The handles of every top-level window, front to back.
def top_level_windows() -> list[int]:
    handles: list[int] = []

    # Notes the window and asks for the next one.
    def note(handle: int | None, _: int) -> bool:
        handles.append(handle or 0)
        return True

    if not _enum_windows(_WINDOW_CALLBACK(note), 0):
        raise _fail("EnumWindows")

    return handles


# The id of the process that made the window, 0 when the window no longer exists.
def window_process_id(handle: int) -> int:
    process_id = wintypes.DWORD()
    _get_window_thread_process_id(handle, ctypes.byref(process_id))
    return process_id.value


# Whether the window has its visible style set.
def is_visible(handle: int) -> bool:
    return bool(_is_window_visible(handle))


# The name of the window's class.
def window_class(handle: int) -> str:
    class_name = ctypes.create_unicode_buffer(CLASS_NAME_LENGTH)
    _get_class_name(handle, class_name, CLASS_NAME_LENGTH)
    return class_name.value


# The window that owns the window, as a window owns its pop-ups, 0 when none does.
def owner_of(handle: int) -> int:
    return _get_window(handle, OWNER) or 0


# Whether another window owns the window.
def is_owned(handle: int) -> bool:
    return owner_of(handle) != 0


# Asks the window to close; the default window procedure then destroys it.
def post_close(handle: int) -> None:
    if not _post_message(handle, CLOSE, 0, 0):
        raise _fail("PostMessageW of WM_CLOSE")
