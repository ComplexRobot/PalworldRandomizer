from functools import cached_property

from driver.rectangle import Rectangle
from driver.show_state import ShowState
from driver.window_reader import WindowReader
from driver.window_state import WindowState
from macos.accessibility import Accessibility
from macos.accessibility_attributes import MINIMIZED, POSITION, SIZE, TITLE
from macos.app_window import AppWindow
from macos.core_graphics import OWNER_ID, CoreGraphics
from macos.mac_window_state import MacWindowState
from macos.visible_area import read_visible_area
from macos.window_owner import WindowOwner

LAYER = "kCGWindowLayer"
BOUNDS = "kCGWindowBounds"
APP_LAYER = 0
TOLERANCE = 1.0


# Reads the app window's title, place, minimized state and focus from the accessibility interface, whether it is on
# the screen from the window server's list, and whether it is zoomed by comparing its place with the main screen's
# area for windows.
class MacWindowReader(WindowReader):
    # Reads the window of the process.
    def __init__(self, accessibility: Accessibility, window: AppWindow, graphics: CoreGraphics,
        process: WindowOwner) -> None:
        self._accessibility = accessibility
        self._window = window
        self._graphics = graphics
        self._process = process

    # The app window's state as the system reports it now.
    def read_window(self) -> WindowState:
        with self._window.element() as window:
            with self._accessibility.attributes(window, (TITLE, POSITION, SIZE, MINIMIZED)) as values:
                values = values or {}
                bounds = _rectangle(values.get(POSITION), values.get(SIZE))
                title = values.get(TITLE)
                minimized = values.get(MINIMIZED) is True

            foreground, focus = self._window.read_focus(window)

        return MacWindowState(title if isinstance(title, str) else "", bounds, self._is_on_screen(bounds), foreground,
            self._show_state(bounds, minimized), focus)

    # Whether the window server lists a window of the app's process with the bounds on the screen.
    def _is_on_screen(self, bounds: Rectangle) -> bool:
        return any(window.get(OWNER_ID) == self._process.process_id and window.get(LAYER) == APP_LAYER
            and _same(_server_bounds(window.get(BOUNDS)), bounds) for window in self._graphics.windows_on_screen())

    # The width of the area for windows, which the Dock at the bottom of the screen does not change. Read once, since
    # each read takes a process.
    @cached_property
    def _area_width(self) -> float:
        return read_visible_area().width

    # Minimized when the system says so, maximized when the window fills the area for windows, normal otherwise.
    def _show_state(self, bounds: Rectangle, minimized: bool) -> ShowState:
        if minimized:
            return ShowState.MINIMIZED

        fills = bounds.width >= self._area_width and _same(bounds, read_visible_area())
        return ShowState.MAXIMIZED if fills else ShowState.NORMAL


# The rectangle of an accessibility position and size, empty when either is missing.
def _rectangle(position: object, size: object) -> Rectangle:
    if not isinstance(position, tuple) or not isinstance(size, tuple):
        return Rectangle(0, 0, 0, 0)

    return Rectangle(position[0], position[1], size[0], size[1])


# The rectangle of the window server's bounds dictionary, empty when it is missing.
def _server_bounds(bounds: object) -> Rectangle:
    if not isinstance(bounds, dict):
        return Rectangle(0, 0, 0, 0)

    return Rectangle(bounds["X"], bounds["Y"], bounds["Width"], bounds["Height"])


# Whether the two rectangles are the same, to within a point.
def _same(first: Rectangle, second: Rectangle) -> bool:
    return all(abs(left - right) <= TOLERANCE for left, right in ((first.left, second.left), (first.top, second.top),
        (first.width, second.width), (first.height, second.height)))
