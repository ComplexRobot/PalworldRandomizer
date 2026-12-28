# Live tests of the window of the published desktop app: its buttons, its move area, its edges and the places where the
# system itself moves it. live_desktop.py runs them.
import sys
import unittest
from collections.abc import Callable

from cases.language_cases import LANGUAGE, open_language_list
from cases.tab_menu import open_first_tab_menu, wait_menu_closed
from cases.window_button import RESTORE, WindowButton
from desktop.limits import WAIT_SECONDS
from desktop.window_steps import click_window_button, place, wait_for_place, wait_for_window, window_button
from desktop.window_test_case import DRAG, ROOM, ROUNDS, WindowTestCase
from driver.drag import point_on_way
from driver.point import Point
from driver.session import Session
from driver.show_state import ShowState
from driver.systems import MAC

# Longer than the host waits for the answer of a page before it shows a message.
MINIMIZED_SECONDS = 15

# The distance by which a smaller window moves up and left for drags in every direction.
UP_AND_LEFT = -60

# The seconds that the pointer rests at the end of a drag across the screen, where the system shows a preview.
PREVIEW_SECONDS = 1.5

# The seconds after a release in which a window that still follows the pointer would move.
REST_SECONDS = 0.5

# The seconds between the steps of a fast drag, during which the system takes it over.
FAST_STEP_SECONDS = 0.004

# How far the pointer goes, across and down, during each click on the strip, and in the quick drag after it. The window
# stays so far from the edges of the screen that xfwm4 does not pull it there.
QUICK_WAYS = ((0, 10), (1, -10), (4, 10))


# The window.
class WindowTests(WindowTestCase):
    # The place of the window, and the left half of the free area, both as they are now.
    def places(self, session: Session) -> tuple[tuple[float, ...], tuple[float, ...]]:
        free = self.system.free_area()
        return place(session.read_window()), (free.left, free.top, free.width // 2, free.height)

    # Waits until the maximize button has exactly the name.
    def wait_for_maximize_name(self, session: Session, step: str, name: str) -> None:
        session.waits.wait_until(step, f"a maximize button with the name {name!r}",
            lambda: window_button(session, WindowButton.MAXIMIZE).name, lambda found: found == name, WAIT_SECONDS)

    # Double-clicks the empty space of the strip.
    def double_click_strip(self, session: Session) -> None:
        session.actions.click(self.empty_strip_point(session), count=2)

    # A double-click on the part of the window, which double_click sends, maximizes the window, and a second one
    # restores its place and size.
    def check_double_click(self, part: str, double_click: Callable[[Session], None]) -> None:
        with self.session() as session:
            before = place(self.wait_for_ui(session))
            double_click(session)
            self.frame.wait_for_maximized(session, f"double-click {part}")
            self.wait_for_layout(session)
            double_click(session)
            wait_for_place(session, f"double-click {part} again", before)

    # Drags the window from the start, a point of its strip, across the screen to the end.
    def drag_window_to(self, session: Session, start: Point, end: Point) -> None:
        self.drag_by(session, start, end.left - start.left, end.top - start.top, rest=PREVIEW_SECONDS)

    # A click on the maximize button closes an open menu and maximizes the window, whose page then still has the keys,
    # and a second click restores its place and size.
    @unittest.skipIf(sys.platform == MAC, "The button of macOS enters full screen, which has a test of its own.")
    def test_the_maximize_button_maximizes_and_restores_the_window(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            before = place(session.read_window())
            open_first_tab_menu(steps)
            click_window_button(session, WindowButton.MAXIMIZE)
            self.frame.wait_for_maximized(session, "click the maximize button")
            wait_menu_closed(steps, "click the maximize button")
            self.wait_for_layout(session)
            self.add_tab(session)
            click_window_button(session, WindowButton.MAXIMIZE)
            wait_for_place(session, "click the maximize button again", before)

    # A double-click on empty space of the strip maximizes the window, and a second one restores its place and size.
    def test_a_double_click_on_the_strip_maximizes_and_restores_the_window(self) -> None:
        self.check_double_click("the strip", self.double_click_strip)

    # The maximize button has the name Restore while the window is maximized and the name Maximize otherwise, whether a
    # click on it or a double-click on the strip changed the window.
    @unittest.skipIf(sys.platform == MAC, "The system draws and names the buttons of macOS.")
    def test_the_maximize_button_has_the_name_restore_in_a_maximized_window(self) -> None:
        with self.session() as session:
            before = place(self.wait_for_ui(session))
            self.wait_for_maximize_name(session, "start the app", WindowButton.MAXIMIZE.value)
            self.maximize(session)
            self.wait_for_maximize_name(session, "click the maximize button", RESTORE)
            self.double_click_strip(session)
            self.wait_for_maximize_name(session, "double-click the strip", WindowButton.MAXIMIZE.value)
            wait_for_place(session, "double-click the strip", before)
            self.wait_for_layout(session)
            self.double_click_strip(session)
            self.wait_for_maximize_name(session, "double-click the strip again", RESTORE)
            self.frame.wait_for_maximized(session, "double-click the strip again")
            self.wait_for_layout(session)
            click_window_button(session, WindowButton.MAXIMIZE)
            self.wait_for_maximize_name(session, "click the maximize button again", WindowButton.MAXIMIZE.value)

    # A double click on the move area maximizes the window, and a second one restores its place and size.
    def test_a_double_click_on_the_move_area_maximizes_and_restores_the_window(self) -> None:
        self.check_double_click("the move area",
            lambda session: self.frame.double_click_move_area(session, self.scale))

    # A click on the minimize button minimizes the window and takes the keys from it. Its page still answers the host
    # then, so that no message shows, which would be a second window.
    def test_the_minimize_button_minimizes_the_window(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            click_window_button(session, WindowButton.MINIMIZE)
            wait_for_window(session, "click the minimize button", "a minimized window without the keys",
                lambda window: window.show_state is ShowState.MINIMIZED and not window.foreground)
            session.waits.hold("leave the window minimized", "one minimized window", session.read_window,
                lambda window: window.show_state is ShowState.MINIMIZED, MINIMIZED_SECONDS)

    # Repeated drags of the move area and of each edge and corner that the system resizes exactly move and resize the
    # window by their exact distance, back and forth. A drag of the move area and one of an edge close an open menu.
    def test_repeated_drags_move_and_resize_the_window_exactly(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            self.make_room(session)
            sides = self.frame.sides

            if sys.platform != MAC:
                self.check_edge_drag(session, (-1, -1), ROOM)
                open_first_tab_menu(steps)
                self.check_window_drag(session, UP_AND_LEFT, UP_AND_LEFT)
                wait_menu_closed(steps, "drag the move area")

            for _ in range(ROUNDS):
                for distance in (DRAG, -DRAG):
                    self.check_window_drag(session, distance, distance)

                for side in sides:
                    self.check_edge_drag(session, side, DRAG)
                    self.check_edge_drag(session, side, -DRAG)

            open_first_tab_menu(steps)
            self.check_edge_drag(session, sides[0], DRAG)
            wait_menu_closed(steps, "drag an edge")

    # Presses the empty space of the strip, moves the pointer by the distance, releases the button at once and moves the
    # pointer away. The window goes the way and does not follow the pointer any further.
    def check_quick_press(self, session: Session, distance: int, way: int) -> None:
        self.wait_for_layout(session)
        left, top, width, height = place(session.read_window())
        point = self.empty_strip_point(session)
        session.actions.press(point)
        session.actions.move(Point(point.left + distance, point.top + distance))
        session.actions.release()
        session.actions.move(Point(point.left + 2 * DRAG, point.top))
        self.clock.sleep(REST_SECONDS)
        step = f"drag the strip quickly by {distance}"
        wait_for_place(session, step, (left + way, top + way, width, height))
        self.frame.wait_for_press(session, step)

    # Drags the empty space of the strip by the distance in fast steps. The window goes exactly as far.
    def check_fast_drag(self, session: Session, distance: int) -> None:
        self.wait_for_layout(session)
        left, top, width, height = place(session.read_window())
        point = self.empty_strip_point(session)
        session.actions.press(point)

        for share in (0.25, 0.5, 0.75, 1):
            self.clock.sleep(FAST_STEP_SECONDS)
            session.actions.move(point_on_way(point, distance, distance, share))

        self.clock.sleep(REST_SECONDS)
        session.actions.release()
        step = f"drag the strip fast by {distance}"
        wait_for_place(session, step, (left + distance, top + distance, width, height))
        self.frame.wait_for_press(session, step)

    # A click on the empty space of the strip leaves the window in its place, also when the pointer moves a little. A
    # quick drag there, a fast one and two slow ones move the window by their exact distances and leave no language list
    # open. macOS moves the window from the press on, so the pointer rests there during a click.
    def test_the_strip_moves_the_window_by_drags_and_not_by_clicks(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            self.make_room(session)

            for twitch, distance in QUICK_WAYS:
                self.check_quick_press(session, 0 if sys.platform == MAC else twitch, 0)

                if sys.platform != MAC:
                    self.check_quick_press(session, distance, distance)

                self.check_fast_drag(session, DRAG)
                self.check_fast_drag(session, -DRAG)
                open_language_list(steps)
                self.check_strip_drag(session, DRAG)
                self.check_strip_drag(session, -DRAG)
                steps.wait("drag the strip", "the list closed", lambda: steps.locators().named(LANGUAGE),
                    lambda rows: not rows)

            self.add_tab(session)

    # The window fills the left half of the screen after a drag to its left edge, as each window of the system does, and
    # has its size back after a drag away from there.
    def test_a_drag_to_the_left_edge_fills_the_left_half(self) -> None:
        with self.session() as session:
            before = place(self.wait_for_ui(session))
            area = self.system.free_area()
            self.drag_window_to(session, self.empty_strip_point(session), Point(area.left, area.center.top))
            step = "drag to the left edge"
            session.waits.wait_until(step, "the window at the left half of the free area",
                lambda: self.places(session), lambda places: all(abs(now - goal) <= self.system.traits.half_error
                    for now, goal in zip(*places, strict=True)), WAIT_SECONDS)
            self.frame.wait_for_press(session, step)
            self.wait_for_layout(session)
            self.drag_window_to(session, self.move_area(session), area.center)
            wait_for_window(session, "drag away from the edge", f"a window of the size {before[2:]}",
                lambda window: place(window)[2:] == before[2:])

    # A drag of the maximized window moves it along with the pointer and gives it its size back. On macOS it keeps the
    # size of the maximized window, as each window of the system does.
    def test_a_drag_from_the_maximized_state_restores_the_window(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session)
            maximized = self.maximize(session)
            size = place(maximized if sys.platform == MAC else before)[2:]
            end = maximized.bounds.center
            self.drag_window_to(session, self.empty_strip_point(session), end)
            restored = wait_for_window(session, "drag the maximized window", f"a window of the size {size}",
                lambda window: window.show_state is ShowState.NORMAL and place(window)[2:] == size)
            self.assertTrue(restored.bounds.left <= end.left <= restored.bounds.left + restored.bounds.width,
                f"The window at {place(restored)} is not at the pointer at {end}.")
