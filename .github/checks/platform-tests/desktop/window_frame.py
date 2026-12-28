from abc import ABC, abstractmethod

from desktop.window_steps import wait_for_window
from driver.point import Point
from driver.session import Session
from driver.show_state import ShowState
from driver.window_state import WindowState

# The height of the row of tabs in a page that is not scaled.
ROW_HEIGHT = 46

# An edge or a corner of the window: -1 for the left or the top one, 1 for the right or the bottom one, 0 for none.
type Side = tuple[int, int]


# The frame of the app's window: where the page leaves room for the window buttons and the move area, and what a drag of
# the window meets. A scale is that at which the web view draws the page.
class WindowFrame(ABC):
    # The edges and corners at which a drag of any length changes the size of the window by exactly that length.
    @property
    @abstractmethod
    def sides(self) -> tuple[Side, ...]:
        pass

    # The middle of the move area, at which a drag moves the window.
    @abstractmethod
    def move_area(self, session: Session, scale: float) -> Point:
        pass

    # Double-clicks the move area, which maximizes the window or restores the maximized one.
    def double_click_move_area(self, session: Session, scale: float) -> None:
        session.actions.click(self.move_area(session, scale), count=2)

    # The left and the right end of the room that the window buttons and the move area leave in the first row.
    @abstractmethod
    def row_ends(self, session: Session, scale: float) -> tuple[float, float]:
        pass

    # The top and the bottom of the first row, between which its buttons lie.
    @abstractmethod
    def row_height(self, session: Session) -> tuple[float, float]:
        pass

    # Waits until the page is laid out for the size of the window, to within the pixels by which a place may be rounded.
    @abstractmethod
    def wait_for_layout(self, session: Session, scale: float, rounding: float) -> None:
        pass

    # Waits after the step, a drag of the window, until the next press can reach the app. Does nothing on a system that
    # loses no press then.
    def wait_for_press(self, session: Session, step: str) -> None:
        pass

    # Has the user's way of maximizing the window maximize it, or restore the maximized one.
    @abstractmethod
    def toggle_maximized(self, session: Session, scale: float) -> None:
        pass

    # Gives the window the width and the height at a place where a drag has an exact end. Leaves the window
    # as it is on a system where each place is one.
    @abstractmethod
    def make_room(self, session: Session, size: tuple[int, int]) -> None:
        pass

    # Fails the step before its drag when the window at one of the two places, each a left, top, width and height, lies
    # where a drag has no exact end.
    @abstractmethod
    def check_room(self, step: str, before: tuple[float, ...], after: tuple[float, ...]) -> None:
        pass

    # Waits until the window is maximized, and returns its state then.
    def wait_for_maximized(self, session: Session, step: str) -> WindowState:
        return wait_for_window(session, step, "a maximized window",
            lambda window: window.show_state is ShowState.MAXIMIZED)
