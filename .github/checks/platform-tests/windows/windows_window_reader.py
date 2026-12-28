from collections.abc import Callable

from driver.app_window_reader import AppWindowReader
from driver.point import Point
from driver.show_state import ShowState
from driver.window_state import WindowState
from windows import win32


# Reads the app window's state from the window manager: its title, its visible frame without the invisible resize
# borders, its visible style, whether it or one of its pop-ups has the keys, and whether it is maximized or minimized.
class WindowsWindowReader(AppWindowReader):
    # Reads the window that window_handle returns.
    def __init__(self, window_handle: Callable[[], int]) -> None:
        self._window_handle = window_handle

    # Returns the window's state.
    def read_window(self) -> WindowState:
        handle = self._window_handle()
        return WindowState(win32.window_title(handle), win32.frame_bounds(handle), win32.is_visible(handle),
            win32.foreground_window() == handle, _show_state(handle))

    # AppWindowReader: whether the top-level window at the point is this one.
    def takes_pointer_at(self, point: Point) -> bool:
        return win32.window_at(point) == self._window_handle()


# How the system shows the window.
def _show_state(handle: int) -> ShowState:
    if win32.is_minimized(handle):
        return ShowState.MINIMIZED

    return ShowState.MAXIMIZED if win32.is_maximized(handle) else ShowState.NORMAL
