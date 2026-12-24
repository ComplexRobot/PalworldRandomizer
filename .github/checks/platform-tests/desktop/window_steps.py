from collections.abc import Callable

from cases.locators import Locators
from cases.window_button import WindowButton
from desktop.limits import WAIT_SECONDS
from driver.control import Control
from driver.role import Role
from driver.session import Session
from driver.show_state import ShowState
from driver.window_state import WindowState

# The title of the app's window.
TITLE = "Palworld Randomizer"

# The left, top, width and height of a window in whole points.
type Place = tuple[int, int, int, int]


# The window's place, rounded to whole points.
def place(window: WindowState) -> Place:
    bounds = window.bounds
    return round(bounds.left), round(bounds.top), round(bounds.width), round(bounds.height)


# Waits until accept takes the window's state, and returns it.
def wait_for_window(session: Session, step: str, expected: str, accept: Callable[[WindowState], bool]) -> WindowState:
    return session.waits.wait_until(step, expected, session.read_window, accept, WAIT_SECONDS)


# Waits until the window is a normal one at the place.
def wait_for_place(session: Session, step: str, goal: Place) -> None:
    wait_for_window(session, step, f"a normal window at {goal}",
        lambda window: window.show_state is ShowState.NORMAL and place(window) == goal)


# The window's controls with the role.
def controls(session: Session, role: Role) -> list[Control]:
    return [control for control in session.read_controls().walk() if control.role is role]


# The window button, found by any of its accessible names.
def window_button(session: Session, button: WindowButton) -> Control:
    return Locators(session.read_controls()).window_button(button)


# Clicks the middle of the window button.
def click_window_button(session: Session, button: WindowButton) -> None:
    session.actions.click(window_button(session, button).bounds.center)
