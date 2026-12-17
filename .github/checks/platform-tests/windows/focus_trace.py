import ctypes
import os
from ctypes import wintypes

from driver.clock import Clock
from driver.point import Point
from windows import win32

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_dwmapi = ctypes.WinDLL("dwmapi")

ROOT = 2
ROOT_OWNER = 3
EXTENDED_STYLE = -20
TOPMOST = 0x00000008
CLOAKED = 14
QUERY_LIMITED_INFORMATION = 0x1000
GET_FOREGROUND_LOCK_TIMEOUT = 0x2000
CLASS_NAME_LENGTH = 256
PATH_LENGTH = 1024
MOST_WINDOWS_ABOVE = 8
MILLISECONDS_PER_SECOND = 1000


# Sets the result and argument types of the function and returns it.
def _declare[Function](function: Function, result: type | None, *arguments: type) -> Function:
    function.restype = result
    function.argtypes = arguments
    return function


_get_foreground_window = _declare(_user32.GetForegroundWindow, wintypes.HWND)
_window_from_point = _declare(_user32.WindowFromPoint, wintypes.HWND, wintypes.POINT)
_get_ancestor = _declare(_user32.GetAncestor, wintypes.HWND, wintypes.HWND, wintypes.UINT)
_get_class_name = _declare(_user32.GetClassNameW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
_get_window_rect = _declare(_user32.GetWindowRect, wintypes.BOOL, wintypes.HWND, ctypes.c_void_p)
_get_window_long = _declare(_user32.GetWindowLongW, wintypes.LONG, wintypes.HWND, ctypes.c_int)
_system_parameters_info = _declare(_user32.SystemParametersInfoW, wintypes.BOOL, wintypes.UINT, wintypes.UINT,
    ctypes.c_void_p, wintypes.UINT)
_open_process = _declare(_kernel32.OpenProcess, wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
_query_image_name = _declare(_kernel32.QueryFullProcessImageNameW, wintypes.BOOL, wintypes.HANDLE, wintypes.DWORD,
    wintypes.LPWSTR, ctypes.c_void_p)
_close_handle = _declare(_kernel32.CloseHandle, wintypes.BOOL, wintypes.HANDLE)
_dwm_get_window_attribute = _declare(_dwmapi.DwmGetWindowAttribute, ctypes.c_long, wintypes.HWND, wintypes.DWORD,
    ctypes.c_void_p, wintypes.DWORD)


# Prints, for the focus trial, which window has the foreground, which window the system finds at a point and which
# visible windows lie above the app window and overlap it. Names a window by its handle, class, process image and
# flags, never by its title. Each line starts with FOCUS-TRACE and the milliseconds since the trace began.
class FocusTrace:
    # Traces around the app window of the handle and prints the foreground lock time-out.
    def __init__(self, app_window: int, clock: Clock) -> None:
        self._app_window = app_window
        self._app_process = win32.window_process_id(app_window)
        self._clock = clock
        self._start = clock.now()
        timeout = wintypes.DWORD()
        _system_parameters_info(GET_FOREGROUND_LOCK_TIMEOUT, 0, ctypes.byref(timeout), 0)
        self._print(f"start: app {self._describe(app_window)}, foreground lock time-out {timeout.value} ms")

    # Prints the foreground window, the window at the point and the windows above the app window under the label.
    def record(self, label: str, point: Point) -> None:
        foreground = _get_foreground_window() or 0
        hit = _window_from_point(wintypes.POINT(round(point.left), round(point.top))) or 0
        self._print(f"{label}: foreground {self._describe(foreground)} (root owner "
            f"{self._describe(_get_ancestor(foreground, ROOT_OWNER) or 0 if foreground else 0)}); "
            f"at {round(point.left)},{round(point.top)} {self._describe(hit)} (root "
            f"{self._describe(_get_ancestor(hit, ROOT) or 0 if hit else 0)}); app minimized "
            f"{win32.is_minimized(self._app_window)}; above the app: [{'; '.join(self._windows_above())}]")

    # Prints the line with its time.
    def _print(self, text: str) -> None:
        elapsed = round((self._clock.now() - self._start) * MILLISECONDS_PER_SECOND)
        print(f"FOCUS-TRACE +{elapsed} ms {text}", flush=True)

    # The visible top-level windows in front of the app window that overlap it, front first.
    def _windows_above(self) -> list[str]:
        app_rectangle = _rectangle(self._app_window)
        above: list[str] = []

        for handle in win32.top_level_windows():
            if handle == self._app_window:
                return above[:MOST_WINDOWS_ABOVE]

            if win32.is_visible(handle) and _overlap(_rectangle(handle), app_rectangle):
                above.append(self._describe(handle))

        return [*above[:MOST_WINDOWS_ABOVE], "the app window is not in the list"]

    # The handle, class, process image and flags of the window, or none.
    def _describe(self, handle: int) -> str:
        if not handle:
            return "none"

        class_name = ctypes.create_unicode_buffer(CLASS_NAME_LENGTH)
        _get_class_name(handle, class_name, CLASS_NAME_LENGTH)
        process = win32.window_process_id(handle)
        flags = ["app process"] if process == self._app_process else []
        flags += ["topmost"] if _get_window_long(handle, EXTENDED_STYLE) & TOPMOST else []
        flags += ["cloaked"] if _is_cloaked(handle) else []
        rectangle = _rectangle(handle)
        return (f"0x{handle:X} class {class_name.value} {_image_name(process)} {rectangle[0]},{rectangle[1]} to "
            f"{rectangle[2]},{rectangle[3]}{''.join(f' {flag}' for flag in flags)}")


# The left, top, right and bottom of the window, zeros when the system gives none.
def _rectangle(handle: int) -> tuple[int, int, int, int]:
    rect = wintypes.RECT()
    _get_window_rect(handle, ctypes.byref(rect))
    return rect.left, rect.top, rect.right, rect.bottom


# Whether the two rectangles share an area.
def _overlap(first: tuple[int, int, int, int], second: tuple[int, int, int, int]) -> bool:
    return first[0] < second[2] and second[0] < first[2] and first[1] < second[3] and second[1] < first[3]


# Whether the window manager hides the window although its visible style is set.
def _is_cloaked(handle: int) -> bool:
    cloaked = wintypes.DWORD()
    _dwm_get_window_attribute(handle, CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
    return cloaked.value != 0


# The file name of the process's image, or its id when the system does not give the name.
def _image_name(process: int) -> str:
    handle = _open_process(QUERY_LIMITED_INFORMATION, False, process)

    if not handle:
        return f"process {process}"

    try:
        path = ctypes.create_unicode_buffer(PATH_LENGTH)
        length = wintypes.DWORD(PATH_LENGTH)
        named = _query_image_name(handle, 0, path, ctypes.byref(length))
        return os.path.basename(path.value) if named else f"process {process}"
    finally:
        _close_handle(handle)
