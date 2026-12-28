from case_fakes.fault import Fault
from cases.geometry import contains
from driver.app_window_reader import AppWindowReader
from driver.point import Point
from driver.rectangle import Rectangle
from driver.show_state import ShowState
from driver.window_state import WindowState
from fakes.controls import APP_TITLE

# The place of the window on the screen.
BOUNDS = Rectangle(100, 100, 800, 600)


# The window of the simulated app: whether it has the foreground, whether its page shows, and the area of another window
# over it, or None. It keeps its place and state, which the live tests of the desktop app cover.
class SimulatedWindow(AppWindowReader):
    # Starts in the foreground with its page. The matching fault lays another window over it.
    def __init__(self, faults: frozenset[Fault]) -> None:
        self._foreground = True
        self._shown = True
        self._cover: Rectangle | None = BOUNDS if Fault.ANOTHER_WINDOW_COVERS_THE_APP in faults else None

    # WindowReader: the window's state now.
    def read_window(self) -> WindowState:
        return WindowState(APP_TITLE, BOUNDS, True, self._foreground, ShowState.NORMAL)

    # AppWindowReader: whether the other window does not lie over the point.
    def takes_pointer_at(self, point: Point) -> bool:
        return self._cover is None or not contains(self._cover, point)

    # Opens another window over the area, which takes the foreground.
    def cover(self, area: Rectangle) -> None:
        self._cover = area
        self._foreground = False

    # Closes the other window, which gives the foreground back.
    def uncover(self) -> None:
        self._cover = None
        self._foreground = True

    # Whether the page has the keyboard focus.
    @property
    def has_focus(self) -> bool:
        return self._foreground and self._shown

    # Gives the keyboard focus away, as the page does when its browser opens or shows another of its own tabs.
    def lose_focus(self) -> None:
        self._shown = False
