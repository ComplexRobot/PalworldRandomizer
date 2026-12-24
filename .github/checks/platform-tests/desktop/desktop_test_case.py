import sys
import unittest
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from unittest import mock

from cases.case_context import CaseContext
from cases.locators import Locators
from cases.other_window import OtherWindow
from cases.window_button import WINDOW_BUTTON_NAMES
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.this_system import this_system
from desktop.window_frame import ROW_HEIGHT
from desktop.window_steps import controls
from driver.clock import Clock
from driver.control import Control
from driver.desktop_executable import desktop_executable
from driver.desktop_target import DesktopTarget
from driver.phases import UI_SHOWN
from driver.role import Role
from driver.session import Session
from driver.window_state import WindowState

# The most characters of a control's line in the message of a failed step.
LISTED_WIDTH = 200


# A test of the published desktop app through the platform driver of the system that it runs on. It starts the app that
# DESKTOP_APP names once or more, waits until the whole UI shows, which is after the splash closed, sends real input
# and judges what the system reports: the window's state and the controls that the accessibility interface lists.
class DesktopTestCase(unittest.TestCase):
    # Builds the target.
    def setUp(self) -> None:
        self.clock = Clock()
        self.system = this_system(self.clock)
        self.target = self.new_target()

    # A driver for one more start of the app.
    def new_target(self) -> DesktopTarget:
        return self.system.new_target(desktop_executable())

    # A session of the test on the target that prints its evidence to the output.
    def session(self) -> Session:
        return Session(self.id(), self.target, self.clock, sys.stdout)

    # The session of an app that start starts, without a wait for its window in the foreground.
    @contextmanager
    def session_started_by(self, start: Callable[[], None]) -> Iterator[Session]:
        with mock.patch.object(self.target.app, "start", start), self.session() as session:
            yield session

    # The steps of the shared cases in the session, once the whole UI shows, with the other window, if any.
    def shared_steps(self, session: Session, other_window: OtherWindow | None = None) -> CaseContext:
        self.wait_for_ui(session)
        return CaseContext(session, self.system.traits.profile, other_window, None)

    # What the app wrote to its output.
    def output(self) -> str:
        return "".join(self.target.app.logs().values())

    # Waits until the app wrote the line that starts with the text to its output.
    def wait_for_output(self, session: Session, step: str, start: str, limit_seconds: float) -> None:
        session.waits.wait_until(step, f"the line {start!r} in the app's output", self.output,
            lambda output: start in output, limit_seconds)

    # Waits until the app wrote that its whole UI shows and the accessibility interface lists its search box, which
    # WebKit does only after the first read, and returns the window's state then.
    def wait_for_ui(self, session: Session) -> WindowState:
        self.wait_for_output(session, "show the UI", UI_SHOWN, START_SECONDS)
        started = self.clock.now()
        self.wait_for_search_box(session, "find the search box", "without text", lambda box: box.value == "")
        print(f"The driver found the search box {self.clock.now() - started:.2f} s after the UI showed.")
        return session.read_window()

    # Waits until the window holds exactly one text box that accept takes, and returns it.
    def wait_for_search_box(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        return session.waits.wait_until(step, f"one text box {expected}", lambda: controls(session, Role.TEXT_BOX),
            lambda boxes: len(boxes) == 1 and accept(boxes[0]), WAIT_SECONDS)[0]

    # Clicks the search box and waits until it has the keys.
    def click_search_box(self, session: Session) -> None:
        box, = controls(session, Role.TEXT_BOX)
        session.actions.click(box.bounds.center)
        self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)

    # Waits until the window lists a control that accept takes, and returns the first one. A failure names every control
    # that the system lists instead.
    def wait_for_control(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        accepted, _ = session.waits.wait_until(step, expected, lambda: _accepted_and_listed(session, accept),
            lambda state: bool(state[0]), WAIT_SECONDS)
        return accepted[0]

    # The number of tabs in the tab strip.
    def tab_count(self, session: Session) -> int:
        return len(Locators(session.read_controls()).strip().tabs)

    # Waits until the tab strip has as many tabs.
    def wait_for_tab_count(self, session: Session, step: str, expected: int) -> None:
        session.waits.wait_until(step, f"{expected} tabs", lambda: self.tab_count(session),
            lambda count: count == expected, WAIT_SECONDS)

    # Presses the shortcut for a new tab and waits until the strip has one more.
    def add_tab(self, session: Session) -> None:
        before = self.tab_count(session)
        session.actions.press_keys(self.system.traits.modifier, "t")
        self.wait_for_tab_count(session, "press the shortcut for a new tab", before + 1)

    # The button of the language list and the settings button, the last two buttons of the page in the first row.
    def strip_end(self, session: Session, scale: float = 1) -> list[Control]:
        top = session.read_window().bounds.top
        buttons = [button for button in controls(session, Role.BUTTON) if button.name not in WINDOW_BUTTON_NAMES
            and top < button.bounds.center.top < top + ROW_HEIGHT * scale]
        return sorted(buttons, key=lambda button: button.bounds.left)[-2:]


# The controls of the window that accept takes, and a line for each control that the system lists.
def _accepted_and_listed(session: Session, accept: Callable[[Control], bool]) -> tuple[list[Control], list[str]]:
    root = session.read_controls()
    return [control for control in root.walk() if accept(control)], [line[:LISTED_WIDTH] for line in root.outline(0)]
