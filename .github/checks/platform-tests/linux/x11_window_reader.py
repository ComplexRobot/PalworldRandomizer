from driver.app_window_reader import AppWindowReader
from driver.point import Point
from driver.show_state import ShowState
from driver.window_owner import WindowOwner
from driver.window_state import WindowState
from linux.app_windows import AppWindows
from linux.x_server import XServer

TITLE = "_NET_WM_NAME"
STATE = "_NET_WM_STATE"
HIDDEN = "_NET_WM_STATE_HIDDEN"
MAXIMIZED = ("_NET_WM_STATE_MAXIMIZED_VERT", "_NET_WM_STATE_MAXIMIZED_HORZ")


# Reads the app window's state from the X server: its title, place and size, visible while the X server maps it, and in
# the foreground while the X server's input focus is on it or on a window inside it. Its show state is the one the
# window manager keeps on it by the Extended Window Manager Hints: minimized while its state holds the hidden atom and
# maximized while it holds both maximized atoms.
class X11WindowReader(AppWindowReader):
    # Reads the window of the app's process from the X server.
    def __init__(self, server: XServer, windows: AppWindows, app: WindowOwner) -> None:
        self._server = server
        self._windows = windows
        self._app = app

    # Returns the app window's state. Fails unless the app has exactly one managed window.
    def read_window(self) -> WindowState:
        window = self._windows.only_window(self._app.process_id)
        return WindowState(self._server.text(TITLE, window), self._server.bounds(window),
            self._server.is_viewable(window), self._has_input_focus(window), self._show_state(window))

    # AppWindowReader: whether the top-level window at the point is this one or the frame that holds it.
    def takes_pointer_at(self, point: Point) -> bool:
        found = self._server.window_at(point)
        return found is not None and self._server.is_within(self._windows.only_window(self._app.process_id), found)

    # Whether the X server sends keys to the window: the input focus is on it or on a window inside it.
    def _has_input_focus(self, window: int) -> bool:
        focus = self._server.input_focus()
        return focus is not None and self._server.is_within(focus, window)

    # How the window manager shows the window.
    def _show_state(self, window: int) -> ShowState:
        states = set(self._server.values(STATE, window))

        if self._server.atom(HIDDEN) in states:
            return ShowState.MINIMIZED

        if all(self._server.atom(name) in states for name in MAXIMIZED):
            return ShowState.MAXIMIZED

        return ShowState.NORMAL
