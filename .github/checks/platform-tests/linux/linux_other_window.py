from Xlib.display import Display

from cases.other_window import OtherWindow
from driver.rectangle import Rectangle
from linux.app_windows import AppWindows
from linux.shown_window import show_window
from linux.x_server import XServer, x_call

# The property that asks a window manager for a window without a frame, which is also its type, and its values, of which
# the first says that the third counts.
HINTS = "_MOTIF_WM_HINTS"
NO_FRAME = [2, 0, 0, 0, 0]


# Another app's window for the cases: a plain window of the test process, which the window manager handles as it does
# those of apps.
class LinuxOtherWindow(OtherWindow):
    # Asks the window manager through the X server and starts with no window open.
    def __init__(self, server: XServer) -> None:
        self._windows = AppWindows(server)
        self._display: Display | None = None

    # OtherWindow: shows the window at the place and size of the area, then asks the window manager for the foreground.
    def open_over(self, area: Rectangle) -> None:
        with x_call("show the other window"):
            self._display = Display()
            window = show_window(self._display, area, {HINTS: (HINTS, NO_FRAME)})

        self._windows.bring_to_front(window.id)

    # OtherWindow: the X server removes the window with its connection.
    def close(self) -> None:
        display = self._display
        self._display = None

        if display is not None:
            with x_call("close the other window"):
                display.close()
