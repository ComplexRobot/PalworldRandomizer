import ctypes
import msvcrt
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path

from driver.c_calls import declare
from driver.driver_error import DriverError
from driver.picture import COLOR_BYTES, Color
from driver.point import Point
from driver.rectangle import Rectangle
from windows.input_record import InputRecord

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_dwmapi = ctypes.WinDLL("dwmapi")

SCREEN_LEFT = 76
SCREEN_TOP = 77
SCREEN_WIDTH = 78
SCREEN_HEIGHT = 79
OWNER = 4
ROOT = 2
ROOT_OWNER = 3
EXTENDED_FRAME_BOUNDS = 9
VIRTUAL_KEY_TO_SCAN_CODE = 0
NO_KEY = -1
SHIFT_STATE_BITS = 8
KEY_DOWN_BIT = 0x8000
WORK_AREA = 0x30
PER_MONITOR_AWARE_V2 = -4
ACCESS_DENIED = 5
SHARING_VIOLATION = 32
READ_AND_WRITE = 0xC0000000
READ = 0x80000000
SHARE_EVERY_USE = 0x7
OPEN_EXISTING = 3
INVALID_HANDLE = wintypes.HANDLE(-1).value
CLASS_NAME_LENGTH = 256
QUERY_LIMITED_INFORMATION = 0x1000
PATH_LENGTH = 32768
POP_UP = 0x80000000
SHOWN = 0x10000000
BORDER = 0x00800000
TOPMOST = 0x00000008
TOOL_WINDOW = 0x00000080
WINDOW_BACKGROUND_BRUSH = 6
CLOSE = 0x0010
QUIT = 0x0012
MESSAGE_FAILED = -1
HIT_TEST = 0x0084
LEFT_BUTTON = 1
MOVING_OR_SIZING = 2
KEEP_ORDER = 0x0004
READ_CONTRAST = 0x0042
SET_CONTRAST = 0x0043
SAVE_AND_ANNOUNCE = 0x3
CONTRAST_ON = 0x1
CONTRAST_AVAILABLE = 0x2
HIGHLIGHT = 13

_WINDOW_CALLBACK = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


# The system's WNDCLASSEXW structure, which describes a class of windows.
class _WindowClass(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("style", wintypes.UINT), ("lpfnWndProc", ctypes.c_void_p),
        ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON), ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR), ("hIconSm", wintypes.HICON)]


# The system's GUITHREADINFO structure, which describes what the windows of a thread are doing.
class _GuiThreadInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD), ("windows", wintypes.HWND * 6),
        ("rcCaret", wintypes.RECT)]


# The system's HIGHCONTRASTW structure, which describes the setting of the contrast theme.
class _HighContrast(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwFlags", wintypes.DWORD), ("lpszDefaultScheme", wintypes.LPWSTR)]


_send_input = declare(_user32.SendInput, wintypes.UINT, wintypes.UINT, ctypes.c_void_p, ctypes.c_int)
_get_cursor_pos = declare(_user32.GetCursorPos, wintypes.BOOL, ctypes.c_void_p)
_get_system_metrics = declare(_user32.GetSystemMetrics, ctypes.c_int, ctypes.c_int)
_enum_windows = declare(_user32.EnumWindows, wintypes.BOOL, _WINDOW_CALLBACK, wintypes.LPARAM)
_get_window_thread_process_id = declare(_user32.GetWindowThreadProcessId, wintypes.DWORD, wintypes.HWND,
    ctypes.c_void_p)
_get_window_text_length = declare(_user32.GetWindowTextLengthW, ctypes.c_int, wintypes.HWND)
_get_window_text = declare(_user32.GetWindowTextW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
_is_window_visible = declare(_user32.IsWindowVisible, wintypes.BOOL, wintypes.HWND)
_get_window = declare(_user32.GetWindow, wintypes.HWND, wintypes.HWND, wintypes.UINT)
_get_ancestor = declare(_user32.GetAncestor, wintypes.HWND, wintypes.HWND, wintypes.UINT)
_is_zoomed = declare(_user32.IsZoomed, wintypes.BOOL, wintypes.HWND)
_is_iconic = declare(_user32.IsIconic, wintypes.BOOL, wintypes.HWND)
_get_foreground_window = declare(_user32.GetForegroundWindow, wintypes.HWND)
_get_gui_thread_info = declare(_user32.GetGUIThreadInfo, wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p)
_is_hung_app_window = declare(_user32.IsHungAppWindow, wintypes.BOOL, wintypes.HWND)
_set_foreground_window = declare(_user32.SetForegroundWindow, wintypes.BOOL, wintypes.HWND)
_show_window = declare(_user32.ShowWindow, wintypes.BOOL, wintypes.HWND, ctypes.c_int)
_set_window_pos = declare(_user32.SetWindowPos, wintypes.BOOL, wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, wintypes.UINT)
_get_sys_color = declare(_user32.GetSysColor, wintypes.DWORD, ctypes.c_int)
_vk_key_scan = declare(_user32.VkKeyScanW, ctypes.c_short, wintypes.WCHAR)
_map_virtual_key = declare(_user32.MapVirtualKeyW, wintypes.UINT, wintypes.UINT, wintypes.UINT)
_get_async_key_state = declare(_user32.GetAsyncKeyState, ctypes.c_short, ctypes.c_int)
_system_parameters_info = declare(_user32.SystemParametersInfoW, wintypes.BOOL, wintypes.UINT, wintypes.UINT,
    ctypes.c_void_p, wintypes.UINT)
_set_process_dpi_awareness_context = declare(_user32.SetProcessDpiAwarenessContext, wintypes.BOOL,
    ctypes.c_ssize_t)
_dwm_get_window_attribute = declare(_dwmapi.DwmGetWindowAttribute, ctypes.c_long, wintypes.HWND, wintypes.DWORD,
    ctypes.c_void_p, wintypes.DWORD)
_window_from_point = declare(_user32.WindowFromPoint, wintypes.HWND, wintypes.POINT)
_get_class_name = declare(_user32.GetClassNameW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
_register_class = declare(_user32.RegisterClassExW, wintypes.ATOM, ctypes.c_void_p)
_unregister_class = declare(_user32.UnregisterClassW, wintypes.BOOL, wintypes.LPCWSTR, wintypes.HINSTANCE)
_create_window = declare(_user32.CreateWindowExW, wintypes.HWND, wintypes.DWORD, wintypes.LPCWSTR,
    wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
    wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p)
_get_message = declare(_user32.GetMessageW, wintypes.BOOL, ctypes.c_void_p, wintypes.HWND, wintypes.UINT,
    wintypes.UINT)
_translate_message = declare(_user32.TranslateMessage, wintypes.BOOL, ctypes.c_void_p)
_dispatch_message = declare(_user32.DispatchMessageW, ctypes.c_ssize_t, ctypes.c_void_p)
_post_message = declare(_user32.PostMessageW, wintypes.BOOL, wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
    wintypes.LPARAM)
_send_message = declare(_user32.SendMessageW, ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
    wintypes.LPARAM)
_post_thread_message = declare(_user32.PostThreadMessageW, wintypes.BOOL, wintypes.DWORD, wintypes.UINT,
    wintypes.WPARAM, wintypes.LPARAM)
_get_module_handle = declare(_kernel32.GetModuleHandleW, wintypes.HMODULE, wintypes.LPCWSTR)
_get_current_thread_id = declare(_kernel32.GetCurrentThreadId, wintypes.DWORD)
_create_file = declare(_kernel32.CreateFileW, wintypes.HANDLE, wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
    ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
_open_process = declare(_kernel32.OpenProcess, wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
_query_full_process_image_name = declare(_kernel32.QueryFullProcessImageNameW, wintypes.BOOL, wintypes.HANDLE,
    wintypes.DWORD, wintypes.LPWSTR, ctypes.c_void_p)
_close_handle = declare(_kernel32.CloseHandle, wintypes.BOOL, wintypes.HANDLE)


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


# The file name of the program that runs as the process.
def program_name(process_id: int) -> str:
    process = _open_process(QUERY_LIMITED_INFORMATION, False, process_id)

    if not process:
        raise _fail("OpenProcess")

    path = ctypes.create_unicode_buffer(PATH_LENGTH)

    try:
        if not _query_full_process_image_name(process, 0, path, ctypes.byref(wintypes.DWORD(PATH_LENGTH))):
            raise _fail("QueryFullProcessImageNameW")
    finally:
        _close_handle(process)

    return Path(path.value).name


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


# Whether the window is maximized.
def is_maximized(handle: int) -> bool:
    return bool(_is_zoomed(handle))


# Whether the window is minimized.
def is_minimized(handle: int) -> bool:
    return bool(_is_iconic(handle))


# Whether the thread of the window is in the loop in which the system moves and sizes a window.
def is_moving_or_sizing(handle: int) -> bool:
    info = _GuiThreadInfo(cbSize=ctypes.sizeof(_GuiThreadInfo))

    if not _get_gui_thread_info(_get_window_thread_process_id(handle, None), ctypes.byref(info)):
        raise _fail("GetGUIThreadInfo")

    return bool(info.flags & MOVING_OR_SIZING)


# Whether the system counts the window as one that does not respond.
def is_hung(handle: int) -> bool:
    return bool(_is_hung_app_window(handle))


# The top-level window to which the system sends the keys, such as a dialog, 0 when none has them.
def key_window() -> int:
    return _get_foreground_window() or 0


# The top-level window that owns the window the system sends keys to, 0 when none has the keys.
def foreground_window() -> int:
    foreground = key_window()
    return (_get_ancestor(foreground, ROOT_OWNER) or 0) if foreground else 0


# Asks the system to bring the window to the foreground. The system may refuse without an error.
def request_foreground(handle: int) -> None:
    _set_foreground_window(handle)


# The top-level window that holds the point on the screen, 0 when none does.
def window_at(point: Point) -> int:
    found = _window_from_point(wintypes.POINT(round(point.left), round(point.top)))
    return (_get_ancestor(found, ROOT) or 0) if found else 0


# What the window at the point on the screen says is there, as a code of WM_NCHITTEST. The system asks the same before
# it acts on the pointer.
def hit_test(point: Point) -> int:
    left, top = round(point.left), round(point.top)
    return _send_message(_window_from_point(wintypes.POINT(left, top)), HIT_TEST, 0, top << 16 | left)


# The id of the thread that calls this.
def current_thread_id() -> int:
    return _get_current_thread_id()


# Registers the class of the name for windows of this process that the system's default window procedure handles.
def register_window_class(name: str) -> None:
    window_class = _WindowClass(cbSize=ctypes.sizeof(_WindowClass),
        lpfnWndProc=ctypes.cast(_user32.DefWindowProcW, ctypes.c_void_p).value, hInstance=_get_module_handle(None),
        hbrBackground=WINDOW_BACKGROUND_BRUSH, lpszClassName=name)

    if not _register_class(ctypes.byref(window_class)):
        raise _fail(f"RegisterClassExW of {name}")


# Removes the class of the name, whose windows are all destroyed.
def unregister_window_class(name: str) -> None:
    if not _unregister_class(name, _get_module_handle(None)):
        raise _fail(f"UnregisterClassW of {name}")


# Shows a new top-most pop-up window of the class with a border at the bounds, kept off
# the taskbar, and returns its handle. The calling thread owns the window and has to handle
# its messages.
def create_pop_up_window(class_name: str, bounds: Rectangle) -> int:
    handle = _create_window(TOPMOST | TOOL_WINDOW, class_name, None, POP_UP | SHOWN | BORDER, round(bounds.left),
        round(bounds.top), round(bounds.width), round(bounds.height), None, None, _get_module_handle(None), None)

    if not handle:
        raise _fail(f"CreateWindowExW of class {class_name}")

    return handle


# Hands each message of the calling thread to its window until the thread gets the message to quit.
def run_messages() -> None:
    message = wintypes.MSG()

    while (result := _get_message(ctypes.byref(message), None, 0, 0)) != 0:
        if result == MESSAGE_FAILED:
            raise _fail("GetMessageW")

        _translate_message(ctypes.byref(message))
        _dispatch_message(ctypes.byref(message))


# Asks the window to close; the default window procedure then destroys it.
def post_close(handle: int) -> None:
    if not _post_message(handle, CLOSE, 0, 0):
        raise _fail("PostMessageW of WM_CLOSE")


# Asks the thread of the id to stop handling messages.
def post_quit(thread_id: int) -> None:
    if not _post_thread_message(thread_id, QUIT, 0, 0):
        raise _fail("PostThreadMessageW of WM_QUIT")


# Shows the window with the show command, such as SW_MAXIMIZE.
def show_window(handle: int, command: int) -> None:
    _show_window(handle, command)


# Gives the window the bounds, which include the invisible resize borders. A window can keep a larger least size.
def place_window(handle: int, bounds: Rectangle) -> None:
    if not _set_window_pos(handle, None, round(bounds.left), round(bounds.top), round(bounds.width),
        round(bounds.height), KEEP_ORDER):
        raise _fail("SetWindowPos")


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


# The flags of the setting of the contrast theme, and the name of its theme, empty without one.
def contrast_setting() -> tuple[int, str]:
    setting = _HighContrast(cbSize=ctypes.sizeof(_HighContrast))

    if not _system_parameters_info(READ_CONTRAST, setting.cbSize, ctypes.byref(setting), 0):
        raise _fail("SystemParametersInfoW of SPI_GETHIGHCONTRAST")

    return setting.dwFlags, setting.lpszDefaultScheme or ""


# Asks the system to give the setting of the contrast theme the flags and the theme of the name, and to tell the running
# apps. The call can report a timeout although the system changes the setting, so only contrast_setting tells the end.
def request_contrast(flags: int, theme: str) -> None:
    setting = _HighContrast(ctypes.sizeof(_HighContrast), flags, theme)
    _system_parameters_info(SET_CONTRAST, setting.cbSize, ctypes.byref(setting), SAVE_AND_ANNOUNCE)


# The color that the present theme gives the part of the windows with the index, such as HIGHLIGHT. The system holds its
# red in the lowest byte.
def system_color(index: int) -> Color:
    red, green, blue = _get_sys_color(index).to_bytes(COLOR_BYTES, "little")
    return red, green, blue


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


# Opens the file without sharing it, which the system refuses while a process has it open. Returns the handle, or
# INVALID_HANDLE after a refusal.
def _open_alone(path: Path) -> int:
    return _create_file(str(path), READ_AND_WRITE, 0, None, OPEN_EXISTING, 0, None)


# Opens the file for reading and shares it with every use of other programs, also with one that renames or removes it,
# which Python does not do. Returns a file descriptor as an opener of Python's open, which hands over the flags. Raises
# the error of the system as Python does.
def open_shared(path: str, flags: int) -> int:
    handle = _create_file(path, READ, SHARE_EVERY_USE, None, OPEN_EXISTING, 0, None)

    if handle == INVALID_HANDLE:
        raise ctypes.WinError(ctypes.get_last_error())

    return msvcrt.open_osfhandle(handle, flags)


# Whether a process has the file open.
def is_open(path: Path) -> bool:
    handle = _open_alone(path)

    if handle != INVALID_HANDLE:
        _close_handle(handle)
        return False

    if ctypes.get_last_error() != SHARING_VIOLATION:
        raise _fail("CreateFileW")

    return True


# Holds the file open in the block and shares it with no other program.
@contextmanager
def held_file(path: Path) -> Iterator[None]:
    handle = _open_alone(path)

    if handle == INVALID_HANDLE:
        raise _fail("CreateFileW")

    try:
        yield
    finally:
        _close_handle(handle)


# Makes the process take and give every place on the screen in physical pixels, as UI Automation reports them. Does
# nothing when the process already chose.
def use_physical_pixels() -> None:
    if not _set_process_dpi_awareness_context(PER_MONITOR_AWARE_V2) and ctypes.get_last_error() != ACCESS_DENIED:
        raise _fail("SetProcessDpiAwarenessContext")


# The rectangle of the system's RECT.
def _rectangle(rect: wintypes.RECT) -> Rectangle:
    return Rectangle(rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)
