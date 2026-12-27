from collections.abc import Callable

from cases.geometry import bottom, right
from desktop.limits import WAIT_SECONDS
from desktop.window_frame import ROW_HEIGHT, Side, WindowFrame
from desktop.window_steps import controls, place
from driver.clock import Clock
from driver.point import Point
from driver.rectangle import Rectangle
from driver.repeated_event import RepeatedEvent
from driver.role import Role
from driver.session import Session
from driver.step_failure import StepFailure
from driver.window_state import WindowState

# The width of the room at the left of the window that the page leaves to the buttons of the system, and the width of
# the move area beside that room.
BUTTON_ROOM = 84
MOVE_AREA_WIDTH = 46

# How far the first tab lies to the right of that room in a page that is not scaled.
TAB_DISTANCE = 82

# The least distance that a drag with an exact end keeps from the menu bar, the Dock and the edges of the screen. The
# system holds each window there for a while.
CLEARANCE = 20

# The seconds after which the system is asked again to give the window its bounds.
PLACE_REPEAT_SECONDS = 1


# The frame of macOS, whose own buttons lie over the page at the left of its first row, with the move area beside them.
class MacFrame(WindowFrame):
    # Reads the area that the menu bar and the Dock leave free with free_area, and gives the window its bounds with
    # place_window. The clock times how soon it asks for them again.
    def __init__(self, free_area: Callable[[], Rectangle], place_window: Callable[[Rectangle], None],
        clock: Clock) -> None:
        self._free_area = free_area
        self._place_window = place_window
        self._clock = clock

    # WindowFrame: the right edge and the bottom right corner. A press on the bottom edge between the corners moves each
    # window with a title bar.
    @property
    def sides(self) -> tuple[Side, ...]:
        return (1, 0), (1, 1)

    # WindowFrame: beside the room for the buttons.
    def move_area(self, session: Session, scale: float) -> Point:
        window = session.read_window().bounds
        return Point(window.left + BUTTON_ROOM + MOVE_AREA_WIDTH / 2 * scale, window.top + ROW_HEIGHT / 2 * scale)

    # WindowFrame: from the move area to the right edge of the window.
    def row_ends(self, session: Session, scale: float) -> tuple[float, float]:
        window = session.read_window().bounds
        return window.left + BUTTON_ROOM + MOVE_AREA_WIDTH * scale, right(window)

    # WindowFrame: the height of the row of tabs.
    def row_height(self, session: Session) -> tuple[float, float]:
        top = session.read_window().bounds.top
        return top, top + ROW_HEIGHT

    # WindowFrame: waits until the first tab, which lies where the tests take hold, is beside the room for the buttons,
    # exactly so in a page that is not scaled. Some versions of WebKit keep text at 9 points or more in a page that is
    # made smaller, and the app icon before the tab grows with the text.
    def wait_for_layout(self, session: Session, scale: float, rounding: float) -> None:
        self.wait_for_tabs(session, "lay out the page", BUTTON_ROOM, scale, 0 if scale == 1 else rounding)

    # Waits until the first tab lies beside a room of the width at the left of the window, to within the rounding.
    def wait_for_tabs(self, session: Session, step: str, room: float, scale: float = 1, rounding: float = 0) -> None:
        expected = room + TAB_DISTANCE * scale
        session.waits.wait_until(step, f"the first tab {expected} points into the window",
            lambda: controls(session, Role.TAB)[0].bounds.left - session.read_window().bounds.left,
            lambda distance: abs(round(distance) - expected) <= rounding, WAIT_SECONDS)

    # WindowFrame: double-clicks the move area, because the green button enters full screen.
    def toggle_maximized(self, session: Session, scale: float) -> None:
        session.actions.click(self.move_area(session, scale), count=2)

    # WindowFrame: puts the window into the middle of the free area.
    def make_room(self, session: Session, size: tuple[int, int]) -> None:
        width, height = size
        center = self._free_area().center
        goal = (round(center.left - width / 2), round(center.top - height / 2), width, height)
        request = RepeatedEvent(self._clock, lambda: self._place_window(Rectangle(*goal)), PLACE_REPEAT_SECONDS)

        # The window's state. Asks for the goal when the window is elsewhere.
        def read_window() -> WindowState:
            window = session.read_window()

            if place(window) != goal:
                request.send()

            return window

        session.waits.wait_until("place the window", f"the window at {goal}", read_window,
            lambda window: place(window) == goal, WAIT_SECONDS)

    # WindowFrame: takes a place that keeps CLEARANCE from the edges of the free area.
    def check_room(self, step: str, before: tuple[float, ...], after: tuple[float, ...]) -> None:
        area = self._free_area()

        for left, top, width, height in (before, after):
            distance = min(left - area.left, top - area.top, right(area) - left - width, bottom(area) - top - height)

            if distance < CLEARANCE:
                raise StepFailure(step, f"{CLEARANCE} points between the window and the edges of the free area {area}, "
                    "at which macOS holds a window, before and after the drag",
                    f"{distance} points for the window at {(left, top, width, height)}, so no drag started")
