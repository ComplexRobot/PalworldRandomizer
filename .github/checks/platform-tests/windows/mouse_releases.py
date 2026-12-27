# The windows that let go of the mouse. A window that captured the mouse gets all of its input, and Windows tells other
# programs when a capture ends.
import ctypes
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from ctypes import wintypes

from driver.c_calls import declare
from driver.driver_error import DriverError

_user32 = ctypes.WinDLL("user32")

CAPTURE_END = 0x0009
OUT_OF_CONTEXT = 0
KEEP_MESSAGE = 0

_EVENT_CALLBACK = ctypes.WINFUNCTYPE(None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND, wintypes.LONG,
    wintypes.LONG, wintypes.DWORD, wintypes.DWORD)

_set_event_hook = declare(_user32.SetWinEventHook, wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.HMODULE,
    _EVENT_CALLBACK, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD)
_unhook_event = declare(_user32.UnhookWinEvent, wintypes.BOOL, wintypes.HANDLE)
_peek_message = declare(_user32.PeekMessageW, wintypes.BOOL, ctypes.c_void_p, wintypes.HWND, wintypes.UINT,
    wintypes.UINT, wintypes.UINT)


# Watches the windows of every program during the block, which gets a function that returns the handles of those that
# let go of the mouse since the start of the block. Windows calls note only while the thread looks for a message, so
# the function does that first.
@contextmanager
def watch_mouse_releases() -> Iterator[Callable[[], list[int]]]:
    released: list[int] = []

    # Keeps the window of the event.
    @_EVENT_CALLBACK
    def note(_: int, event: int, window: int | None, *rest: int) -> None:
        released.append(window or 0)

    # The handles so far.
    def read() -> list[int]:
        _peek_message(ctypes.byref(wintypes.MSG()), None, 0, 0, KEEP_MESSAGE)
        return list(released)

    hook = _set_event_hook(CAPTURE_END, CAPTURE_END, None, note, 0, 0, OUT_OF_CONTEXT)

    if not hook:
        raise DriverError("SetWinEventHook failed")

    try:
        yield read
    finally:
        _unhook_event(hook)
