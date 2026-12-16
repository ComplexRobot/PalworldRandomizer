import ctypes
from collections.abc import Sequence
from ctypes import wintypes

from driver.driver_error import DriverError
from driver.rectangle import Rectangle
from windows.input_record import InputRecord

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_dwmapi = ctypes.WinDLL("dwmapi")

SCREEN_LEFT = 76
SCREEN_TOP = 77
SCREEN_WIDTH = 78
SCREEN_HEIGHT = 79
OWNER = 4
ROOT_OWNER = 3
EXTENDED_FRAME_BOUNDS = 9
VIRTUAL_KEY_TO_SCAN_CODE = 0
NO_KEY = -1
SHIFT_STATE_BITS = 8
KEY_DOWN_BIT = 0x8000
WORK_AREA = 0x30
PER_MONITOR_AWARE_V2 = -4
ACCESS_DENIED = 5
MILLISECONDS_PER_SECOND = 1000

_WINDOW_CALLBACK = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


# Sets the result and argument types of the function and returns it.
def _declare[Function](function: Function, result: type | None, *arguments: type) -> Function:
    function.restype = result
    function.argtypes = arguments
    return function


_send_input = _declare(_user32.SendInput, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_int)
_get_cursor_pos = _declare(_user32.GetCursorPos, wintypes.BOOL, ctypes.c_void_p)
_get_system_metrics = _declare(_user32.GetSystemMetrics, ctypes.c_int, ctypes.c_int)
_enum_windows = _declare(_user32.EnumWindows, wintypes.BOOL, _WINDOW_CALLBACK, wintypes.LPARAM)
_get_window_thread_process_id = _declare(_user32.GetWindowThreadProcessId, wintypes.DWORD, wintypes.HWND,
    ctypes.c_void_p)
_get_window_text_length = _declare(_user32.GetWindowTextLengthW, ctypes.c_int, wintypes.HWND)
_get_window_text = _declare(_user32.GetWindowTextW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
_is_window_visible = _declare(_user32.IsWindowVisible, wintypes.BOOL, wintypes.HWND)
_get_window = _declare(_user32.GetWindow, wintypes.HWND, wintypes.HWND, wintypes.UINT)
_get_ancestor = _declare(_user32.GetAncestor, wintypes.HWND, wintypes.HWND, wintypes.UINT)
_is_zoomed = _declare(_user32.IsZoomed, wintypes.BOOL, wintypes.HWND)
_is_iconic = _declare(_user32.IsIconic, wintypes.BOOL, wintypes.HWND)
_get_foreground_window = _declare(_user32.GetForegroundWindow, wintypes.HWND)
_set_foreground_window = _declare(_user32.SetForegroundWindow, wintypes.BOOL, wintypes.HWND)
_show_window = _declare(_user32.ShowWindow, wintypes.BOOL, wintypes.HWND, ctypes.c_int)
_vk_key_scan = _declare(_user32.VkKeyScanW, ctypes.c_short, wintypes.WCHAR)
_map_virtual_key = _declare(_user32.MapVirtualKeyW, wintypes.UINT, wintypes.UINT, wintypes.UINT)
_get_async_key_state = _declare(_user32.GetAsyncKeyState, ctypes.c_short, ctypes.c_int)
_get_double_click_time = _declare(_user32.GetDoubleClickTime, wintypes.UINT)
_system_parameters_info = _declare(_user32.SystemParametersInfoW, wintypes.BOOL, wintypes.UINT, wintypes.UINT,
    ctypes.c_void_p, wintypes.UINT)
_set_process_dpi_awareness_context = _declare(_user32.SetProcessDpiAwarenessContext, wintypes.BOOL,
    ctypes.c_ssize_t)
_dwm_get_window_attribute = _declare(_dwmapi.DwmGetWindowAttribute, ctypes.c_long, wintypes.HWND, wintypes.DWORD,
    ctypes.c_void_p, wintypes.DWORD)


# The DriverError for the failed call, with the system's last error.
def _fail(call: str) -> DriverError:
    return DriverError(f"{call} failed: {ctypes.FormatError(ctypes.get_last_error()).strip()}")


# Sends the records through the system's input stream in one call, so that no other input comes between them.
def send_input(records: Sequence[InputRecord]) -> None:
    array = (InputRecord * len(records))(*records)
    sent = _send_input(len(records), array, ctypes.sizeof(InputRecord))

    if sent != len(records):
        raise _fail(f"SendInput of {len(records)} events, which took {sent},")


# Where the pointer is on the screen.
def cursor_position() -> tuple[int, int]:
    point = wintypes.POINT()

    if not _get_cursor_pos(ctypes.byref(point)):
        raise _fail("GetCursorPos")

    return point.x, point.y


# The area of all screens together.
def virtual_screen() -> Rectangle:
    metrics = (SCREEN_LEFT, SCREEN_TOP, SCREEN_WIDTH, SCREEN_HEIGHT)
    return Rectangle(*(_get_system_metrics(metric) for metric in metrics))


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


# The title of the window.
def window_title(handle: int) -> str:
    ctypes.set_last_error(0)
    length = _get_window_text_length(handle)
    text = ctypes.create_unicode_buffer(length + 1)

    if not _get_window_text(handle, text, length + 1) and ctypes.get_last_error():
        raise _fail("GetWindowTextW")

    return text.value


# Whether the window has its visible style set.
def is_visible(handle: int) -> bool:
    return bool(_is_window_visible(handle))


# Whether another window owns the window, as a window owns its pop-ups.
def is_owned(handle: int) -> bool:
    return bool(_get_window(handle, OWNER))


# Whether the window is maximized.
def is_maximized(handle: int) -> bool:
    return bool(_is_zoomed(handle))


# Whether the window is minimized.
def is_minimized(handle: int) -> bool:
    return bool(_is_iconic(handle))


# The top-level window that owns the window the system sends keys to, 0 when none has the keys.
def foreground_window() -> int:
    foreground = _get_foreground_window()
    return (_get_ancestor(foreground, ROOT_OWNER) or 0) if foreground else 0


# Asks the system to bring the window to the foreground. The system may refuse without an error.
def request_foreground(handle: int) -> None:
    _set_foreground_window(handle)


# Shows the window with the show command, such as SW_MAXIMIZE.
def show_window(handle: int, command: int) -> None:
    _show_window(handle, command)


# The visible frame of the window, without the invisible resize borders.
def frame_bounds(handle: int) -> Rectangle:
    frame = wintypes.RECT()
    result = _dwm_get_window_attribute(handle, EXTENDED_FRAME_BOUNDS, ctypes.byref(frame), ctypes.sizeof(frame))

    if result < 0:
        raise DriverError(f"DwmGetWindowAttribute failed with HRESULT 0x{result & 0xFFFFFFFF:08X}")

    return _rectangle(frame)


# The area of the main screen that the taskbar leaves free.
def work_area() -> Rectangle:
    area = wintypes.RECT()

    if not _system_parameters_info(WORK_AREA, 0, ctypes.byref(area), 0):
        raise _fail("SystemParametersInfoW")

    return _rectangle(area)


# The virtual key that types the character on the keyboard layout, and the modifiers it needs as the bits Shift 1,
# Control 2 and Alt 4.
def key_of_character(character: str) -> tuple[int, int]:
    scanned = _vk_key_scan(character)

    if scanned == NO_KEY:
        raise DriverError(f"no key of the keyboard layout types {character!r}")

    return scanned & 0xFF, (scanned >> SHIFT_STATE_BITS) & 0xFF


# The scan code of the virtual key.
def scan_code(virtual_key: int) -> int:
    return _map_virtual_key(virtual_key, VIRTUAL_KEY_TO_SCAN_CODE)


# Whether the system holds the virtual key or mouse button down.
def is_down(virtual_key: int) -> bool:
    return bool(_get_async_key_state(virtual_key) & KEY_DOWN_BIT)


# The most seconds between two clicks that the system counts as one double-click.
def double_click_seconds() -> float:
    return _get_double_click_time() / MILLISECONDS_PER_SECOND


# Makes the process take and give every place on the screen in physical pixels, as UI Automation reports them. Does
# nothing when the process already chose.
def use_physical_pixels() -> None:
    if not _set_process_dpi_awareness_context(PER_MONITOR_AWARE_V2) and ctypes.get_last_error() != ACCESS_DENIED:
        raise _fail("SetProcessDpiAwarenessContext")


# The rectangle of the system's RECT.
def _rectangle(rect: wintypes.RECT) -> Rectangle:
    return Rectangle(rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)
