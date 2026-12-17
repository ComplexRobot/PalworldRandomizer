import ctypes
import os
from ctypes import wintypes

from driver.clock import Clock
from driver.point import Point
from windows import win32

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

ROOT = 2
ROOT_OWNER = 3
QUERY_LIMITED_INFORMATION = 0x1000
GET_FOREGROUND_LOCK_TIMEOUT = 0x2000
CLASS_NAME_LENGTH = 256
PATH_LENGTH = 1024
MOST_WINDOWS_LISTED = 8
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
_system_parameters_info = _declare(_user32.SystemParametersInfoW, wintypes.BOOL, wintypes.UINT, wintypes.UINT,
    ctypes.c_void_p, wintypes.UINT)
_open_process = _declare(_kernel32.OpenProcess, wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
_query_image_name = _declare(_kernel32.QueryFullProcessImageNameW, wintypes.BOOL, wintypes.HANDLE, wintypes.DWORD,
    wintypes.LPWSTR, ctypes.c_void_p)
_close_handle = _declare(_kernel32.CloseHandle, wintypes.BOOL, wintypes.HANDLE)


# Prints, for the focus trial, which window holds the foreground, which top-level window
# the system finds at a point, where the app window and the foreground window sit in the
# stacking order of the visible top-level windows, and which visible windows lie above the
# app window and overlap it. Names a window by its handle, class and process image only.
# Each line starts with FOCUS-TRACE and the milliseconds since the trace began.
class FocusTrace:
    # Traces around the app window of the handle and prints the foreground lock time-out.
    def __init__(self, app_window: int, clock: Clock) -> None:
        self._app_window = app_window
        self._clock = clock
        self._start = clock.now()
        timeout = wintypes.DWORD()
        _system_parameters_info(GET_FOREGROUND_LOCK_TIMEOUT, 0, ctypes.byref(timeout), 0)
        self._print(f"app {_describe(app_window)}, foreground lock time-out {timeout.value} ms")

    # Prints the foreground window, the top-level window at the point and the stacking order under the label.
    def record(self, label: str, point: Point) -> None:
        foreground = _get_foreground_window() or 0
        foreground_root = _get_ancestor(foreground, ROOT_OWNER) or 0 if foreground else 0
        hit = _window_from_point(wintypes.POINT(round(point.left), round(point.top))) or 0
        hit_root = _get_ancestor(hit, ROOT) or 0 if hit else 0
        self._print(f"{label}: foreground {_describe(foreground)} (root owner {_describe(foreground_root)}); "
            f"at the click point {round(point.left)},{round(point.top)} {_describe(hit_root)}"
            f"{' (the app window)' if hit_root == self._app_window else ''}; app minimized "
            f"{win32.is_minimized(self._app_window)}; {self._stacking(foreground_root)}")

    # Prints the line with its time.
    def _print(self, text: str) -> None:
        elapsed = round((self._clock.now() - self._start) * MILLISECONDS_PER_SECOND)
        print(f"FOCUS-TRACE +{elapsed} ms {text}", flush=True)

    # Where the app window and the foreground window sit among the visible top-level
    # windows, front first, and the visible windows in front of the app window that
    # overlap it.
    def _stacking(self, foreground_root: int) -> str:
        visible = [handle for handle in win32.top_level_windows() if win32.is_visible(handle)]

        if self._app_window not in visible:
            return f"stacking: the app window is not among the {len(visible)} visible top-level windows"

        app_place = visible.index(self._app_window)
        app_rectangle = _rectangle(self._app_window)
        above = [_describe(handle) for handle in visible[:app_place]
            if _overlap(_rectangle(handle), app_rectangle)]
        text = f"stacking: app window at place {app_place + 1} of {len(visible)} visible top-level windows"

        if foreground_root == self._app_window:
            text += ", and it holds the foreground"
        elif foreground_root in visible:
            foreground_place = visible.index(foreground_root)
            side = "behind" if foreground_place < app_place else "in front of"
            text += f", {side} the foreground window at place {foreground_place + 1}"
        else:
            text += ", and the foreground window is not among them"

        return f"{text}; overlapping it from in front: [{'; '.join(above[:MOST_WINDOWS_LISTED])}]"


# The handle, class and process image of the window, or none.
def _describe(handle: int) -> str:
    if not handle:
        return "none"

    class_name = ctypes.create_unicode_buffer(CLASS_NAME_LENGTH)
    _get_class_name(handle, class_name, CLASS_NAME_LENGTH)
    return f"0x{handle:X} class {class_name.value} {_image_name(win32.window_process_id(handle))}"


# The left, top, right and bottom of the window, zeros when the system gives none.
def _rectangle(handle: int) -> tuple[int, int, int, int]:
    rect = wintypes.RECT()
    _get_window_rect(handle, ctypes.byref(rect))
    return rect.left, rect.top, rect.right, rect.bottom


# Whether the two rectangles share an area.
def _overlap(first: tuple[int, int, int, int], second: tuple[int, int, int, int]) -> bool:
    return first[0] < second[2] and second[0] < first[2] and first[1] < second[3] and second[1] < first[3]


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
