from math import ceil

from desktop.desktop_test_case import DesktopTestCase
from desktop.window_frame import Side
from desktop.window_steps import Place, place, wait_for_window
from driver.clock import Clock
from driver.input_actions import InputActions
from driver.point import Point
from driver.session import Session
from driver.window_state import WindowState

# The distance of a short drag in both directions, and the distance from an edge of the window at which one takes hold.
DRAG = 20
EDGE_INSET = 2

# The least steps of a drag, the most pixels of one step and the seconds after each. Mutter ignores the drag of an edge
# once the pointer is 64 pixels away before it takes hold.
LEAST_STEPS = 4
LONGEST_STEP = 40
STEP_SECONDS = 0.05

# The seconds that the pointer rests at the end of a drag across the screen, where the system shows a preview.
REST_SECONDS = 1.5

# The distance by which a test makes the window smaller for drags in every direction.
ROOM = 100

# The rounds of repeated drags.
ROUNDS = 3

# The tabs that a test adds, more than fit side by side at their full width.
MANY_TABS = 8

# The least width and height that the app gives its window, and the size of the window for drags with an exact end.
LEAST_SIZE = (480, 360)
DRAG_SIZE = (LEAST_SIZE[0] + ROOM, LEAST_SIZE[1] + ROOM)

# The pixels by which the system may miss a side of a control in a page that is not drawn at 100 percent.
ROUNDING = 2


# A test that also moves the window of the app and changes its size.
class WindowTestCase(DesktopTestCase):
    # Notes that the web view draws the page at its own scale.
    def setUp(self) -> None:
        super().setUp()
        self.scale = 1.0

    # The middle of the move area.
    def move_area(self, session: Session) -> Point:
        return self.system.frame.move_area(session, self.scale)

    # Waits until the page is laid out for the size of the window, to within the pixels by which a place may be rounded.
    def wait_for_layout(self, session: Session, rounding: int = 0) -> None:
        self.system.frame.wait_for_layout(session, self.scale, rounding)

    # Puts the window where a drag has an exact end, where the system needs that for the size.
    def make_room(self, session: Session, size: tuple[int, int] = DRAG_SIZE) -> None:
        self.system.frame.make_room(session, self.target.app, size)
        self.wait_for_layout(session)

    # Has the user's way of maximizing the window do so, waits until the page is laid out for it, to within the
    # rounding, and returns the window's state then.
    def maximize(self, session: Session, rounding: int = 0) -> WindowState:
        self.system.frame.toggle_maximized(session, self.scale)
        self.system.frame.wait_for_maximized(session, "maximize the window")
        self.wait_for_layout(session, rounding)
        return session.read_window()

    # Drags from the point by the distances with the input of the session, as drag does.
    def drag_by(self, session: Session, start: Point, right: float, down: float, hold: float = 0,
        rest: float = 0) -> None:
        drag(session.actions, self.clock, start, right, down, hold, rest)

    # Drags the move area by the distances once the page is laid out for the window, and waits until the window moved by
    # them.
    def check_window_drag(self, session: Session, right: int, down: int) -> None:
        self.wait_for_layout(session)
        self.check_drag(session, "the move area", self.move_area(session), right, down, (right, down, 0, 0))

    # Drags the move area across the screen to the point.
    def drag_window_to(self, session: Session, end: Point) -> None:
        start = self.move_area(session)
        self.drag_by(session, start, end.left - start.left, end.top - start.top, rest=REST_SECONDS)

    # Drags the point, on the named part of the window, by the distances, and waits until the window's left, top, width
    # and height changed by those of the change, to within the rounding.
    def check_drag(self, session: Session, part: str, start: Point, right: float, down: float,
        change: tuple[float, float, float, float], hold: float = 0, rounding: int = 0) -> None:
        step = f"drag {part} by {right}, {down}"
        before = place(session.read_window())
        expected = tuple(now + by for now, by in zip(before, change, strict=True))
        self.system.frame.check_room(step, before, expected)
        self.drag_by(session, start, right, down, hold)
        wait_for_window(session, step, f"the window at {expected}, to within {rounding}", lambda window: all(
            abs(now - then) <= rounding for now, then in zip(place(window), expected, strict=True)))

    # Drags the edges on the side by the distance, and waits until the window changed by it.
    def check_edge_drag(self, session: Session, side: Side, distance: int) -> None:
        across, down = side
        start = edge_point(place(session.read_window()), side)
        self.check_drag(session, f"the edges {across}, {down}", start, distance, distance, (distance * (across < 0),
            distance * (down < 0), distance * across, distance * down), self.system.traits.edge_hold)


# Presses the left button of the actions at the point, holds it there for a time on the clock, moves the pointer by the
# distances in steps, lets it rest and releases the button.
def drag(actions: InputActions, clock: Clock, start: Point, right: float, down: float, hold: float,
    rest: float) -> None:
    steps = max(LEAST_STEPS, ceil(max(abs(right), abs(down)) / LONGEST_STEP))
    actions.press(start)
    clock.sleep(hold)

    for step in range(1, steps + 1):
        actions.move(Point(start.left + right * step / steps, start.top + down * step / steps))
        clock.sleep(STEP_SECONDS)

    clock.sleep(rest)
    actions.release()


# Where a drag of the side takes hold of the window at the place.
def edge_point(window: Place, side: Side) -> Point:
    left, top, width, height = window
    across, down = side
    return Point(_edge_place(left, width, across), _edge_place(top, height, down))


# Where a drag takes hold on one axis of the window: at its near edge for the side -1, at its far edge for 1 and in the
# middle for 0.
def _edge_place(start: int, size: int, side: int) -> float:
    return {-1: start + EDGE_INSET, 0: start + size / 2, 1: start + size - EDGE_INSET - 1}[side]
