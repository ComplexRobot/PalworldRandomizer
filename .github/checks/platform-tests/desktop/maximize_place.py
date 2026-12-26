from cases.geometry import bottom, right
from cases.window_button import WindowButton
from desktop.limits import WAIT_SECONDS
from desktop.window_steps import window_button
from driver.point import Point
from driver.session import Session
from driver.show_state import ShowState
from windows import win32

# The codes by which a window tells Windows that the pointer is on its maximize button and on the edge at its top.
MAXIMIZE_BUTTON = 9
TOP_EDGE = 12

# The height of the edge at the top of a window that is not maximized.
TOP_EDGE_HEIGHT = 4


# Waits until Windows finds its maximize button in the place of the page's one and nowhere else, to within the
# rounding. Moves the pointer away from the button first, over which Windows 11 shows its snap layouts.
def wait_for_maximize_place(session: Session, step: str, rounding: int = 0) -> None:
    leave_buttons(session)
    session.waits.wait_until(step, "Windows to find the maximize button where the page draws it",
        lambda: _wrong_places(session, rounding), lambda wrong: not any(wrong.values()), WAIT_SECONDS)


# Waits until the window has the state, the page draws its maximize button under the point, and Windows finds its own
# one between the same sides. Leaves the pointer where it is.
def wait_for_click_place(session: Session, step: str, state: ShowState, point: Point, limit_seconds: float) -> None:
    session.waits.wait_until(step, f"a {state.value} window with its maximize button at {point}",
        lambda: _click_place(session, point), lambda found: found == (state, True, []), limit_seconds)


# How the system shows the window, whether the page draws its maximize button under the point, and the pixels at the
# sides of that button at which Windows finds its own one but the page does not draw it, or the other way round.
def _click_place(session: Session, point: Point) -> tuple[ShowState, bool, list[tuple[int, int]]]:
    state = session.read_window().show_state
    button = window_button(session, WindowButton.MAXIMIZE).bounds
    left, end = round(button.left), round(right(button))
    sides = {place: Point(place, point.top) for place in (left - 1, left, end - 1, end)}
    return state, left <= point.left < end, _wrong(sides, MAXIMIZE_BUTTON, left, end, 0)


# Moves the pointer to the lower half of the window, away from the window buttons.
def leave_buttons(session: Session) -> None:
    bounds = session.read_window().bounds
    session.actions.move(Point(bounds.center.left, bounds.top + bounds.height * 3 / 4))


# The pixels in the row and in the column through the middle of the page's maximize button at which Windows finds its
# maximize button but the page does not draw it, or the other way round, and those at the top at which Windows does not
# find the edge that resizes a window that is not maximized. Leaves out as many pixels on both sides of each border as
# the rounding says.
def _wrong_places(session: Session, rounding: int) -> dict[str, list[tuple[int, int]]]:
    window = session.read_window()
    area, button = window.bounds, window_button(session, WindowButton.MAXIMIZE).bounds
    edge = area.top if window.show_state is ShowState.MAXIMIZED else area.top + TOP_EDGE_HEIGHT
    row = {left: Point(left, button.center.top) for left in range(round(area.left), round(right(area)))}
    column = {top: Point(button.center.left, top) for top in range(round(area.top), round(bottom(area)))}
    return {"row": _wrong(row, MAXIMIZE_BUTTON, button.left, right(button), rounding),
        "column": _wrong(column, MAXIMIZE_BUTTON, edge, bottom(button), rounding),
        "edge": _wrong(column, TOP_EDGE, area.top, edge, rounding)}


# The places of the points, by their number on one axis, at which Windows finds the part of the code outside of the
# start and the end, or not between them.
def _wrong(points: dict[int, Point], code: int, start: float, end: float, rounding: int) -> list[tuple[int, int]]:
    return _runs([place for place, point in points.items()
        if (win32.hit_test(point) == code) != (start <= place < end)
        and min(abs(place + 0.5 - start), abs(place + 0.5 - end)) > rounding])


# The runs of numbers without a gap in the sorted numbers, each as its first and its last one.
def _runs(numbers: list[int]) -> list[tuple[int, int]]:
    starts = [number for number in numbers if number - 1 not in numbers]
    ends = [number for number in numbers if number + 1 not in numbers]
    return list(zip(starts, ends, strict=True))
