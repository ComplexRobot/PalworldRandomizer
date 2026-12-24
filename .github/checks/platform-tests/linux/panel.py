from Xlib import X, Xatom
from Xlib.display import Display

STRUT = "_NET_WM_STRUT"
STRUT_BITS = 32


# A panel of the desktop for the time of a test: a window over the whole width of the screen, whose height the window
# manager keeps free of other windows at the bottom, and as much more as asked for at the top.
class Panel:
    # Shows the panel with the heights at the top and at the bottom of the screen.
    def __init__(self, top: int, bottom: int) -> None:
        self._display = Display()
        screen = self._display.screen()
        window = screen.root.create_window(0, screen.height_in_pixels - bottom, screen.width_in_pixels, bottom, 0,
            screen.root_depth, X.InputOutput, X.CopyFromParent, background_pixel=screen.white_pixel)
        window.change_property(self._atom("_NET_WM_WINDOW_TYPE"), Xatom.ATOM, STRUT_BITS,
            [self._atom("_NET_WM_WINDOW_TYPE_DOCK")])
        window.change_property(self._atom(STRUT), Xatom.CARDINAL, STRUT_BITS, [0, 0, top, bottom])
        window.map()
        self._display.sync()

    # Closes the panel.
    def close(self) -> None:
        self._display.close()

    # The number of the atom with the name.
    def _atom(self, name: str) -> int:
        return self._display.intern_atom(name)
