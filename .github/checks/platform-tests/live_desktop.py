# Live tests of the published desktop app through the platform driver of the system they run on. Each starts the app
# that DESKTOP_APP names, waits until its whole UI shows, which is after the splash closed, sends real input and judges
# what the system reports: the window's state and the controls that the accessibility interface lists. On Linux they
# need the session that linux_session.sh starts, on macOS the Accessibility permission.
import os
import sys
import unittest
from collections.abc import Callable
from pathlib import Path

from driver.clock import Clock
from driver.control import Control
from driver.key import Key
from driver.point import Point
from driver.role import Role
from driver.session import Session
from driver.show_state import ShowState
from driver.target import Target
from driver.window_state import WindowState

WINDOWS = "win32"
MAC = "darwin"
TITLE = "Palworld Randomizer"
UI_SHOWN = "Phase UIShown "
CLOSE_SYMBOL = "\uf369"
TYPED = "pal"
START_SECONDS = 60
WAIT_SECONDS = 10
REOPENED_SECONDS = 3
MODIFIER = Key.COMMAND if sys.platform == MAC else Key.CONTROL

# The parts that the app draws at the end of its title row, each PART_SIZE wide and high, by their number from the edge
# of the window: the right edge, or the left one on macOS.
CLOSE, MAXIMIZE, MINIMIZE, MOVE_AREA = range(4)
PART_SIZE = 46

# The distances of a drag, in both directions, and the distance from the corner of the window at which one takes hold.
DRAG = 20
CORNER_INSET = 2


# The driver of the system for the executable.
def target_of(executable: Path, clock: Clock) -> Target:
    if sys.platform == WINDOWS:
        from windows.windows_app_process import WindowsAppProcess
        from windows.windows_target import windows_target
        return windows_target(WindowsAppProcess(executable, clock), clock)

    if sys.platform == MAC:
        from macos.mac_desktop import mac_desktop
        return mac_desktop(executable, clock).target

    from linux.linux_target import linux_target
    from linux.x_server import XServer
    return linux_target(XServer(), executable, clock)


# The left, top, width and height of the window's place, rounded to whole points.
def place(window: WindowState) -> tuple[int, int, int, int]:
    bounds = window.bounds
    return round(bounds.left), round(bounds.top), round(bounds.width), round(bounds.height)


# The desktop app, started once for each test.
class DesktopTests(unittest.TestCase):
    # Builds the target.
    def setUp(self) -> None:
        self.clock = Clock()
        self.target = target_of(Path(os.environ["DESKTOP_APP"]).resolve(), self.clock)

    # A session of the test on the target that prints its evidence to the output.
    def session(self) -> Session:
        return Session(self.id(), self.target, self.clock, sys.stdout)

    # Waits until the app wrote that its whole UI shows and the accessibility interface lists its search box, which
    # WebKit does only after the first read, and returns the window's state then.
    def wait_for_ui(self, session: Session) -> WindowState:
        session.waits.wait_until("show the UI", f"the line {UI_SHOWN!r} in the app's output",
            lambda: "".join(self.target.app.logs().values()), lambda output: UI_SHOWN in output, START_SECONDS)
        started = self.clock.now()
        self.wait_for_search_box(session, "find the search box", "without text", lambda box: box.value == "")
        print(f"The driver found the search box {self.clock.now() - started:.2f} s after the UI showed.")
        return session.read_window()

    # Waits until accept takes the window's state, and returns it.
    def wait_for_window(self, session: Session, step: str, expected: str,
        accept: Callable[[WindowState], bool]) -> WindowState:
        return session.waits.wait_until(step, expected, session.read_window, accept, WAIT_SECONDS)

    # Waits until the window holds exactly one text box that accept takes, and returns it.
    def wait_for_search_box(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        return session.waits.wait_until(step, f"one text box {expected}", lambda: self.controls(session, Role.TEXT_BOX),
            lambda boxes: len(boxes) == 1 and accept(boxes[0]), WAIT_SECONDS)[0]

    # The window's controls with the role.
    def controls(self, session: Session, role: Role) -> list[Control]:
        return [control for control in session.read_controls().walk() if control.role is role]

    # The number of buttons with the symbol that closes a tab, the one that closes the window among them.
    def close_button_count(self, session: Session) -> int:
        return sum(button.name == CLOSE_SYMBOL for button in self.controls(session, Role.BUTTON))

    # The middle of the part at the end of the title row.
    def part(self, session: Session, number: int) -> Point:
        bounds = session.read_window().bounds
        from_edge = PART_SIZE * (number + 0.5)
        left = bounds.left + from_edge if sys.platform == MAC else bounds.left + bounds.width - from_edge
        return Point(left, bounds.top + PART_SIZE / 2)

    # Presses the left button at the point, moves the pointer DRAG points to the right and down by direction and
    # releases the button there.
    def drag(self, session: Session, start: Point, direction: int) -> None:
        session.actions.press(start)

        for step in range(1, 5):
            distance = direction * DRAG * step / 4
            session.actions.move(Point(start.left + distance, start.top + distance))
            self.clock.sleep(0.05)

        session.actions.release()

    # The started app shows one window with the app's title in the foreground, neither maximized nor minimized.
    def test_the_started_window_is_titled_and_in_the_foreground(self) -> None:
        with self.session() as session:
            window = self.wait_for_ui(session)
            self.assertEqual((TITLE, True, True, ShowState.NORMAL),
                (window.title, window.visible, window.foreground, window.show_state))

    # The search box is empty at first. A click gives it the keys, typed text reaches it with the caret after the text,
    # and Left moves the caret.
    def test_a_click_typed_text_and_keys_reach_the_search_box(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)
            session.actions.type_text(TYPED)
            self.wait_for_search_box(session, f"type {TYPED!r}", f"holding {TYPED!r} with the caret after it",
                lambda box: (box.value, box.caret) == (TYPED, len(TYPED)))
            session.actions.press_keys(Key.LEFT)
            self.wait_for_search_box(session, "press Left", "with the caret one character back",
                lambda box: (box.value, box.caret) == (TYPED, len(TYPED) - 1))

    # The system's modifier with T adds a tab, and with W closes it.
    def test_the_shortcuts_add_and_close_a_tab(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            before = self.close_button_count(session)
            session.actions.press_keys(MODIFIER, "t")
            session.waits.wait_until("press the shortcut for a new tab", f"{before + 1} buttons that close",
                lambda: self.close_button_count(session), lambda count: count == before + 1, WAIT_SECONDS)
            session.actions.press_keys(MODIFIER, "w")
            session.waits.wait_until("press the shortcut to close a tab", f"{before} buttons that close",
                lambda: self.close_button_count(session), lambda count: count == before, WAIT_SECONDS)

    # A click on the maximize button maximizes the window, and a second click restores its place and size.
    def test_the_maximize_button_maximizes_and_restores_the_window(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session)
            session.actions.click(self.part(session, MAXIMIZE))
            maximized = self.wait_for_window(session, "click the maximize button", "a maximized window",
                lambda window: window.show_state is ShowState.MAXIMIZED)
            self.check_free_area(maximized)
            session.actions.click(self.part(session, MAXIMIZE))
            self.wait_for_window(session, "click the maximize button again", f"a normal window at {place(before)}",
                lambda window: window.show_state is ShowState.NORMAL and place(window) == place(before))

    # On Windows, checks that the maximized window leaves the taskbar free.
    def check_free_area(self, window: WindowState) -> None:
        if sys.platform == WINDOWS:
            from windows import win32
            self.assertEqual(win32.work_area(), window.bounds)

    # A click on the minimize button minimizes the window and takes the keys from it.
    def test_the_minimize_button_minimizes_the_window(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.click(self.part(session, MINIMIZE))
            self.wait_for_window(session, "click the minimize button", "a minimized window without the keys",
                lambda window: window.show_state is ShowState.MINIMIZED and not window.foreground)

    # A drag of the move area moves the window by the distance of the drag and keeps its size.
    def test_a_drag_of_the_move_area_moves_the_window(self) -> None:
        with self.session() as session:
            left, top, width, height = place(self.wait_for_ui(session))
            self.drag(session, self.part(session, MOVE_AREA), 1)
            moved = (left + DRAG, top + DRAG, width, height)
            self.wait_for_window(session, "drag the move area", f"the window at {moved}",
                lambda window: place(window) == moved)

    # A drag of the bottom right corner inward makes the window smaller and keeps its place.
    def test_a_drag_of_a_corner_resizes_the_window(self) -> None:
        with self.session() as session:
            window = self.wait_for_ui(session)
            left, top, width, height = place(window)
            corner = Point(window.bounds.left + window.bounds.width - CORNER_INSET,
                window.bounds.top + window.bounds.height - CORNER_INSET)
            self.drag(session, corner, -1)
            resized = (left, top, width - DRAG, height - DRAG)
            self.wait_for_window(session, "drag the bottom right corner", f"the window at {resized}",
                lambda window: place(window) == resized)

    # A click on the close button ends the app without an error.
    def test_the_close_button_ends_the_app(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.click(self.part(session, CLOSE))
            session.expect_clean_exit("click the close button", WAIT_SECONDS)

    # The app opens again right after a close, and its page still answers once the web view of the closed app is gone.
    def test_the_app_opens_again_right_after_its_close(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.click(self.part(session, CLOSE))
            session.expect_clean_exit("click the close button", WAIT_SECONDS)

        with self.session() as session:
            self.wait_for_ui(session)
            self.clock.sleep(REOPENED_SECONDS)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)


if __name__ == "__main__":
    unittest.main(verbosity=2)
