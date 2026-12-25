from Xlib.display import Display

from driver.rectangle import Rectangle
from linux.shown_window import show_window
from linux.x_server import x_call


# A panel of the desktop for the time of a test: a window over the whole width of the screen, whose height the window
# manager keeps free of other windows at the bottom, and as much more as asked for at the top.
class Panel:
    # Shows the panel with the heights at the top and at the bottom of the screen.
    def __init__(self, top: int, bottom: int) -> None:
        with x_call("show the panel"):
            self._display = Display()
            screen = self._display.screen()
            area = Rectangle(0, screen.height_in_pixels - bottom, screen.width_in_pixels, bottom)
            show_window(self._display, area, {
                "_NET_WM_WINDOW_TYPE": ("ATOM", ["_NET_WM_WINDOW_TYPE_DOCK"]),
                "_NET_WM_STRUT": ("CARDINAL", [0, 0, top, bottom]),
            })

    # Closes the panel.
    def close(self) -> None:
        self._display.close()
