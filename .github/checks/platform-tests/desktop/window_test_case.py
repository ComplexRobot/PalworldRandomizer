from cases.locators import Locators
from desktop.desktop_test_case import DesktopTestCase
from desktop.least_window import LEAST_SIZE
from desktop.limits import WAIT_SECONDS
from desktop.window_frame import Side, WindowFrame
from desktop.window_steps import Place, place, wait_for_window
from driver.drag import drag
from driver.point import Point
from driver.session import Session
from driver.show_state import ShowState
from driver.window_state import WindowState

# The distance of a short drag in both directions, and the distance from an edge of the window at which one takes hold.
DRAG = 20
EDGE_INSET = 2

# The distance by which a test makes the window smaller for drags in every direction.
ROOM = 100

# The distance by which a test drags an edge further than the least size of the window allows.
PAST_LEAST_SIZE = 100

# The rounds of repeated drags.
ROUNDS = 3

# The tabs that a test adds, more than fit side by side at their full width.
MANY_TABS = 8

# The size of the window for drags with an exact end.
DRAG_SIZE = (LEAST_SIZE[0] + ROOM, LEAST_SIZE[1] + ROOM)

# The step of shrink_window.
SHRINK_WINDOW = "shrink the window"

# The pixels by which the system may miss a side of a control in a page that is not drawn at 100 percent.
ROUNDING = 2


# A test that also moves the window of the app and changes its size.
class WindowTestCase(DesktopTestCase):
    # Notes that the web view draws the page at its own scale and that the test has dragged nothing yet.
    def setUp(self) -> None:
        super().setUp()
        self.scale = 1.0
        self.drags = 0

    # The frame of the window.
    @property
    def frame(self) -> WindowFrame:
        return self.system.frame(self.target)

    # The middle of the move area.
    def move_area(self, session: Session) -> Point:
        return self.frame.move_area(session, self.scale)

    # The middle of the empty space in the first row of the strip.
    def empty_strip_point(self, session: Session) -> Point:
        return Locators(session.read_controls()).empty_strip_point()

    # Waits until the page is laid out for the size of the window, to within the pixels by which a place may be rounded.
    def wait_for_layout(self, session: Session, rounding: int = 0) -> None:
        self.frame.wait_for_layout(session, self.scale, rounding)

    # The width of the plus.
    def plus_width(self, session: Session) -> float:
        return Locators(session.read_controls()).strip().plus.bounds.width

    # Presses the key with the modifier of the system as often as told, and waits until the page has the scale, at which
    # the plus, whose width in a page that is not scaled is given, is as much wider.
    def scale_page(self, session: Session, key: str, presses: int, scale: float, width: float) -> None:
        for _ in range(presses):
            session.actions.press_keys(self.system.traits.modifier, key)

        self.scale = scale
        session.waits.wait_until(f"press {key!r} {presses} times", f"a plus {width * scale} wide",
            lambda: self.plus_width(session), lambda found: abs(found - width * scale) <= ROUNDING, WAIT_SECONDS)

    # Puts the window where a drag has an exact end, where the system needs that for the size.
    def make_room(self, session: Session, size: tuple[int, int] = DRAG_SIZE) -> None:
        self.frame.make_room(session, size)
        self.wait_for_layout(session)

    # Gives the window its least size, by a drag of its lower right corner where the system does not place it so.
    def shrink_window(self, session: Session) -> None:
        self.make_room(session, LEAST_SIZE)

        if place(session.read_window())[2:] != LEAST_SIZE:
            self.check_least_size(session, (1, 1))

        self.wait_for_layout(session)

    # Has the user's way of maximizing the window do so, waits until the page is laid out for it, to within the
    # rounding, and returns the window's state then.
    def maximize(self, session: Session, rounding: int = 0) -> WindowState:
        self.frame.toggle_maximized(session, self.scale)
        self.frame.wait_for_maximized(session, "maximize the window")
        self.wait_for_layout(session, rounding)
        return session.read_window()

    # Shows the minimized window again, and waits until it is a normal one with the keys.
    def restore(self, session: Session) -> None:
        self.target.app.restore()
        wait_for_window(session, "restore the window", "a normal window with the keys",
            lambda window: window.show_state is ShowState.NORMAL and window.foreground)

    # Drags from the point by the distances with the input of the session, as drag does. Without a hold, the pointer
    # rests after the press as the system needs it to move the window.
    def drag_by(self, session: Session, start: Point, right: float, down: float, hold: float | None = None,
        rest: float = 0) -> None:
        drag(session.actions, self.clock, start, right, down, self.system.traits.move_hold if hold is None else hold,
            rest)

    # Drags the move area by the distances once the page is laid out for the window, to within layout_rounding, and
    # waits until the window moved by them, to within the rounding.
    def check_window_drag(self, session: Session, right: int, down: int, layout_rounding: int = 0,
        rounding: int = 0) -> None:
        self.wait_for_layout(session, layout_rounding)
        self.check_drag(session, "the move area", self.move_area(session), right, down, (right, down, 0, 0),
            rounding=rounding)

    # Drags the empty space of the strip by the distance right and down, as check_window_drag does the move area.
    def check_strip_drag(self, session: Session, distance: int, rounding: int = 0) -> None:
        self.wait_for_layout(session, rounding)
        traits = self.system.traits
        self.check_drag(session, "the empty strip", self.empty_strip_point(session), distance, distance,
            (distance, distance, 0, 0), max(traits.edge_hold, traits.move_hold), rounding or traits.move_error)

    # Drags the point, on the named part of the window, by the distances, and waits until the window's left, top, width
    # and height changed by those of the change, to within the rounding. The step tells which drag of the test it is.
    # The hold is that of drag_by.
    def check_drag(self, session: Session, part: str, start: Point, right: float, down: float,
        change: tuple[float, float, float, float], hold: float | None = None, rounding: int = 0) -> None:
        self.drags += 1
        step = f"drag {self.drags}, {part} by {right}, {down}"
        before = place(session.read_window())
        expected = tuple(now + by for now, by in zip(before, change, strict=True))
        self.frame.check_room(step, before, expected)
        self.drag_by(session, start, right, down, hold)
        wait_for_window(session, step, f"the window at {expected}, to within {rounding}", lambda window: all(
            abs(now - then) <= rounding for now, then in zip(place(window), expected, strict=True)))

    # Drags the edges on the side by the distance, and waits until the window changed by it.
    def check_edge_drag(self, session: Session, side: Side, distance: int) -> None:
        across, down = side
        start = edge_point(place(session.read_window()), side)
        self.check_drag(session, f"the edges {across}, {down}", start, distance, distance, (distance * (across < 0),
            distance * (down < 0), distance * across, distance * down), self.system.traits.edge_hold)

    # Drags the right edge or the lower right corner PAST_LEAST_SIZE further than the window allows, and waits until it
    # has its least size on the side.
    def check_least_size(self, session: Session, side: Side) -> None:
        window = place(session.read_window())
        across, down = side
        _, _, width, height = window
        wider, higher = (LEAST_SIZE[0] - width) * across, (LEAST_SIZE[1] - height) * down
        self.check_drag(session, f"the edges {across}, {down} past the least size", edge_point(window, side),
            wider - PAST_LEAST_SIZE * across, higher - PAST_LEAST_SIZE * down, (0, 0, wider, higher),
            self.system.traits.edge_hold)


# Where a drag of the side takes hold of the window at the place.
def edge_point(window: Place, side: Side) -> Point:
    left, top, width, height = window
    across, down = side
    return Point(_edge_place(left, width, across), _edge_place(top, height, down))


# Where a drag takes hold on one axis of the window: at its near edge for the side -1, at its far edge for 1 and in the
# middle for 0.
def _edge_place(start: int, size: int, side: int) -> float:
    return {-1: start + EDGE_INSET, 0: start + size / 2, 1: start + size - EDGE_INSET - 1}[side]
