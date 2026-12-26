# Live tests of the maximize button of the published desktop app on Windows, where the system has to find it for the
# snap layouts, at each text size and at another scale of the display. live_desktop.py runs them.
from cases.geometry import right
from cases.locators import Locators
from cases.window_button import WindowButton
from desktop.limits import WAIT_SECONDS
from desktop.maximize_place import leave_buttons, wait_for_click_place, wait_for_maximize_place
from desktop.window_steps import click_window_button, place, wait_for_place, wait_for_window, window_button
from desktop.window_test_case import DRAG, EDGE_INSET, ROOM, ROUNDING, WindowTestCase
from driver.point import Point
from driver.session import Session
from driver.show_state import ShowState
from windows import win32
from windows.display_scale import NEXT_SCALE, NEXT_SCALE_STEP, set_display_scale
from windows.text_size import set_text_size

# The text sizes of Windows in percent, the last one its default, and the one at which the live tests click.
TEXT_SIZES = (150, 109, 225, 100)
LARGE_TEXT = 150

# The seconds for which a click must not change the window.
UNCHANGED_SECONDS = 1

# The seconds for which a fast series pauses after each click, about as long as a quick hand does.
CLICK_PAUSE_SECONDS = 0.1

# The seconds within which Windows takes two clicks for a double-click.
DOUBLE_CLICK_SECONDS = 0.5

# The seconds after the last click of a fast series until the window stands still again.
SERIES_REST_SECONDS = 1

# How far below the maximize button a test looks for the snap layouts.
LAYOUTS_DISTANCE = 100

# The class of the window of Windows that holds the snap layouts.
SNAP_LAYOUTS_CLASS = "Xaml_WindowedPopupClass"


# The maximize button of Windows.
class MaximizeButtonTests(WindowTestCase):
    # Sets the text size of Windows in percent until the end of the test, also after a failure.
    def set_text_size(self, percent: int) -> None:
        self.addCleanup(set_text_size, set_text_size(percent))

    # Waits until the maximize button has the width.
    def wait_for_button_width(self, session: Session, width: float) -> None:
        session.waits.wait_until("change the size of the page", f"a maximize button {width} wide",
            lambda: window_button(session, WindowButton.MAXIMIZE).bounds.width,
            lambda found: abs(found - width) <= ROUNDING, WAIT_SECONDS)

    # Clicks the point, and fails when the window changes its place, its size or its state within a second.
    def check_click_keeps_window(self, session: Session, step: str, point: Point) -> None:
        before = session.read_window()
        session.actions.click(point)
        session.waits.hold(step, f"the window {before}", session.read_window, lambda window: window == before,
            UNCHANGED_SECONDS)

    # Clicks the maximize button twice, and checks its place after each click to within the rounding.
    def check_maximize_button(self, session: Session, rounding: int = 0) -> None:
        before = place(session.read_window())
        self.maximize(session, rounding)
        wait_for_maximize_place(session, "maximize the window", rounding)
        click_window_button(session, WindowButton.MAXIMIZE)
        wait_for_place(session, "click the maximize button again", before)
        self.wait_for_layout(session, rounding)
        wait_for_maximize_place(session, "restore the window", rounding)

    # Windows finds the maximize button in the place of the page's one and nowhere else, over which Windows 11 shows its
    # snap layouts, at each text size that the user chooses while the app runs, also in a maximized window.
    def test_the_maximize_button_keeps_its_place_at_each_text_size(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            wait_for_maximize_place(session, "start the app")
            width = window_button(session, WindowButton.MAXIMIZE).bounds.width

            for percent in TEXT_SIZES:
                self.set_text_size(percent)
                self.wait_for_button_width(session, width * percent / 100)
                rounding = 0 if percent == 100 else ROUNDING
                wait_for_maximize_place(session, f"set the text size to {percent} %", rounding)
                self.check_maximize_button(session, rounding)

    # In an app that starts with a large text, a click on the tab strip in the place that the maximize button would have
    # without it, one on the move area and one on the plus leave the window as it is. A drag of the move area moves the
    # window, and so does one of the strip. The minimize button minimizes it and the maximize button maximizes it.
    def test_clicks_beside_the_maximize_button_do_not_maximize_at_a_large_text_size(self) -> None:
        self.set_text_size(LARGE_TEXT)

        with self.session() as session:
            window = self.wait_for_ui(session).bounds
            leave_buttons(session)
            button = window_button(session, WindowButton.MAXIMIZE).bounds.center
            unscaled = window.left + (button.left - window.left) * 100 / LARGE_TEXT
            self.check_click_keeps_window(session, "click the tab strip", Point(unscaled, button.top))
            self.check_click_keeps_window(session, "click the move area", self.move_area(session))
            tabs = self.tab_count(session)
            self.check_click_keeps_window(session, "click the plus",
                Locators(session.read_controls()).strip().plus.bounds.center)
            self.wait_for_tab_count(session, "click the plus", tabs + 1)
            self.check_window_drag(session, DRAG, DRAG, ROUNDING)
            self.check_strip_drag(session, -DRAG, ROUNDING)
            click_window_button(session, WindowButton.MINIMIZE)
            wait_for_window(session, "click the minimize button", "a minimized window",
                lambda window: window.show_state is ShowState.MINIMIZED)
            self.restore(session)
            self.wait_for_layout(session, ROUNDING)
            wait_for_maximize_place(session, "show the window again", ROUNDING)
            self.check_maximize_button(session, ROUNDING)

    # Windows finds the maximize button in its place at another scale of the display, also with a large text. The window
    # gets smaller first, so that the larger one still fits the screen.
    def test_the_maximize_button_keeps_its_place_at_another_display_scale(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.check_edge_drag(session, (1, 1), -3 * ROOM)
            self.wait_for_layout(session)
            width = window_button(session, WindowButton.MAXIMIZE).bounds.width
            self.addCleanup(set_display_scale, set_display_scale(NEXT_SCALE_STEP))
            self.wait_for_button_width(session, width * NEXT_SCALE)
            wait_for_maximize_place(session, f"set the display scale to {NEXT_SCALE}", ROUNDING)
            self.check_maximize_button(session, ROUNDING)
            self.set_text_size(LARGE_TEXT)
            self.wait_for_button_width(session, width * NEXT_SCALE * LARGE_TEXT / 100)
            wait_for_maximize_place(session, f"set the text size to {LARGE_TEXT} %", ROUNDING)
            self.check_maximize_button(session, ROUNDING)

    # Windows shows its snap layouts below the pointer that rests on the maximize button, also with a large text.
    def test_windows_shows_its_snap_layouts_at_a_large_text_size(self) -> None:
        self.set_text_size(LARGE_TEXT)

        with self.session() as session:
            self.wait_for_ui(session)
            button = window_button(session, WindowButton.MAXIMIZE).bounds.center
            session.actions.move(button)
            session.waits.wait_until("rest on the maximize button", f"a window of the class {SNAP_LAYOUTS_CLASS}",
                lambda: win32.window_class(win32.window_at(Point(button.left, button.top + LAYOUTS_DISTANCE))),
                lambda found: found == SNAP_LAYOUTS_CLASS, WAIT_SECONDS)

    # Clicks the point, and once more after each of the states that the window gets from the click before, in a fast
    # series. Lets the window come to rest. After a click that changes the window, its page needs a moment to move the
    # maximize button of the system, and a click in that time misses it.
    def click_fast(self, session: Session, point: Point, *states: ShowState) -> None:
        session.actions.click(point)

        for state in states:
            self.clock.sleep(CLICK_PAUSE_SECONDS)
            wait_for_click_place(session, "click the maximize button in a fast series", state, point,
                DOUBLE_CLICK_SECONDS - CLICK_PAUSE_SECONDS)
            session.actions.click(point)

        self.clock.sleep(SERIES_REST_SECONDS)

    # Each click of a fast series on the maximize button counts, so two leave the window as it was and three maximize
    # it. The window lies in the corner of the screen, where the button stays under the pointer.
    def test_each_click_of_a_fast_series_on_the_maximize_button_counts(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session).bounds
            area = self.system.free_area()
            self.check_window_drag(session, round(right(area) - right(before)), round(area.top - before.top))
            button = window_button(session, WindowButton.MAXIMIZE).bounds
            point = Point(button.left + button.width / 4, button.center.top)
            corner = place(session.read_window())
            self.click_fast(session, point, ShowState.MAXIMIZED)
            window = session.read_window()
            self.assertEqual((ShowState.NORMAL, corner), (window.show_state, place(window)))
            wait_for_maximize_place(session, "click the maximize button twice")
            self.click_fast(session, point, ShowState.MAXIMIZED, ShowState.NORMAL)
            self.assertEqual(ShowState.MAXIMIZED, session.read_window().show_state)
            wait_for_maximize_place(session, "click the maximize button three times")

    # The edge above the maximize button still resizes the window after the window was maximized and restored.
    def test_the_edge_above_the_maximize_button_resizes_the_window(self) -> None:
        with self.session() as session:
            top = self.wait_for_ui(session).bounds.top
            self.check_maximize_button(session)
            button = window_button(session, WindowButton.MAXIMIZE).bounds.center
            self.check_drag(session, "the edge above the maximize button", Point(button.left, top + EDGE_INSET), 0,
                DRAG, (0, DRAG, 0, -DRAG), self.system.traits.edge_hold)
