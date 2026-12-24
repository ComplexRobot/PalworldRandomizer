from collections.abc import Callable

from cases.geometry import bottom, right
from cases.window_button import WindowButton
from desktop.limits import WAIT_SECONDS
from desktop.window_frame import Side, WindowFrame
from desktop.window_steps import click_window_button, wait_for_window, window_button
from driver.desktop_app import DesktopApp
from driver.point import Point
from driver.rectangle import Rectangle
from driver.session import Session
from driver.show_state import ShowState
from driver.window_state import WindowState

EVERY_SIDE = tuple((across, down) for across in (-1, 0, 1) for down in (-1, 0, 1) if across or down)


# The frame of Windows and Linux, on which the page itself draws the window buttons at the right end of the first row,
# with the move area as wide as one of them beside the minimize button.
class DrawnFrame(WindowFrame):
    # Reads through free_area the part of the screen that a maximized window fills.
    def __init__(self, free_area: Callable[[], Rectangle]) -> None:
        self._free_area = free_area

    # WindowFrame: every edge and corner.
    @property
    def sides(self) -> tuple[Side, ...]:
        return EVERY_SIDE

    # WindowFrame: one button's width beside the middle of the minimize button.
    def move_area(self, session: Session, scale: float) -> Point:
        minimize = window_button(session, WindowButton.MINIMIZE).bounds.center
        maximize = window_button(session, WindowButton.MAXIMIZE).bounds.center
        return Point(2 * minimize.left - maximize.left, minimize.top)

    # WindowFrame: from the left edge of the window to the move area.
    def row_ends(self, session: Session, scale: float) -> tuple[float, float]:
        minimize = window_button(session, WindowButton.MINIMIZE).bounds
        return session.read_window().bounds.left, minimize.left - minimize.width

    # WindowFrame: the height of the window buttons.
    def row_height(self, session: Session) -> tuple[float, float]:
        minimize = window_button(session, WindowButton.MINIMIZE).bounds
        return minimize.top, bottom(minimize)

    # WindowFrame: waits until the close button is at the right edge of the window.
    def wait_for_layout(self, session: Session, scale: float, rounding: float) -> None:
        session.waits.wait_until("lay out the page", "the close button at the side of the window",
            lambda: _side_distance(session), lambda distance: abs(distance) <= rounding, WAIT_SECONDS)

    # WindowFrame: clicks the maximize button.
    def toggle_maximized(self, session: Session, scale: float) -> None:
        click_window_button(session, WindowButton.MAXIMIZE)

    # WindowFrame: leaves the window as it is.
    def make_room(self, session: Session, app: DesktopApp, size: tuple[int, int]) -> None:
        pass

    # WindowFrame: waits until the window also fills the free area, because Windows shows it grow and Mutter calls it
    # maximized before that.
    def wait_for_maximized(self, session: Session, step: str) -> WindowState:
        area = self._free_area()
        return wait_for_window(session, step, f"a maximized window at {area}",
            lambda window: window.show_state is ShowState.MAXIMIZED and window.bounds == area)

    # WindowFrame: takes every place.
    def check_room(self, step: str, before: tuple[float, ...], after: tuple[float, ...]) -> None:
        pass


# The distance between the right edges of the close button and the window.
def _side_distance(session: Session) -> float:
    window = session.read_window().bounds
    return right(window) - right(window_button(session, WindowButton.CLOSE).bounds)
