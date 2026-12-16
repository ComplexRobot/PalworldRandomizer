from driver.show_state import ShowState
from driver.window_reader import WindowReader
from driver.window_state import WindowState
from linux.app_windows import AppWindows
from linux.linux_app_process import LinuxAppProcess
from linux.x_server import XServer

TITLE = "_NET_WM_NAME"
STATE = "_NET_WM_STATE"
ACTIVE_WINDOW = "_NET_ACTIVE_WINDOW"
HIDDEN = "_NET_WM_STATE_HIDDEN"
MAXIMIZED = ("_NET_WM_STATE_MAXIMIZED_VERT", "_NET_WM_STATE_MAXIMIZED_HORZ")


# Reads the app window's state from the X server, as the window manager keeps it on the window and on the root window
# by the Extended Window Manager Hints: the window is in the foreground while it is the active window, minimized while
# its state holds the hidden atom and maximized while it holds both maximized atoms.
class X11WindowReader(WindowReader):
    # Reads the window of the app's process from the X server.
    def __init__(self, server: XServer, windows: AppWindows, app: LinuxAppProcess) -> None:
        self._server = server
        self._windows = windows
        self._app = app

    # Returns the app window's state. Fails unless the app has exactly one managed window.
    def read_window(self) -> WindowState:
        window = self._windows.only_window(self._app.process_id)
        return WindowState(self._server.text(TITLE, window), self._server.bounds(window),
            self._server.is_viewable(window), self._server.values(ACTIVE_WINDOW) == (window,),
            self._show_state(window))

    # How the window manager shows the window.
    def _show_state(self, window: int) -> ShowState:
        states = set(self._server.values(STATE, window))

        if self._server.atom(HIDDEN) in states:
            return ShowState.MINIMIZED

        if all(self._server.atom(name) in states for name in MAXIMIZED):
            return ShowState.MAXIMIZED

        return ShowState.NORMAL
