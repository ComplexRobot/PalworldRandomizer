from Xlib import X, Xutil
from Xlib.display import Display

from cases.other_window import OtherWindow
from driver.rectangle import Rectangle
from linux.app_windows import RESTORE
from linux.x_server import XServer

# The property that asks a window manager for a window without a frame, its values, of which the first says that the
# third counts, and the bits of each value.
HINTS = "_MOTIF_WM_HINTS"
NO_FRAME = [2, 0, 0, 0, 0]
HINTS_BITS = 32


# Another app's window for the cases: a plain window of the test process, which the window manager handles as it does
# those of apps.
class LinuxOtherWindow(OtherWindow):
    # Asks the window manager through the X server and starts with no window open.
    def __init__(self, server: XServer) -> None:
        self._server = server
        self._display: Display | None = None

    # OtherWindow: shows the window at the place and size of the area, then asks the window manager for the foreground.
    def open_over(self, area: Rectangle) -> None:
        self._display = Display()
        screen = self._display.screen()
        left, top, width, height = map(round, (area.left, area.top, area.width, area.height))
        window = screen.root.create_window(left, top, width, height, 0, screen.root_depth, X.InputOutput,
            X.CopyFromParent, background_pixel=screen.white_pixel)
        window.set_wm_normal_hints(flags=Xutil.USPosition | Xutil.USSize)
        hints = self._display.intern_atom(HINTS)
        window.change_property(hints, hints, HINTS_BITS, NO_FRAME)
        window.map()
        self._display.sync()
        message, value = RESTORE
        self._server.ask_manager(message, window.id, value)

    # OtherWindow: the X server removes the window with its connection.
    def close(self) -> None:
        if self._display is not None:
            self._display.close()
            self._display = None
