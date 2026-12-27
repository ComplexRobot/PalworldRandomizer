# Live tests of the buttons and the title bar of macOS over the page of the published desktop app. live_desktop.py runs
# them.
from cases.case_context import FIRST_TAB, LAST_TAB, TAB_WORDS
from cases.docking_cases import BESIDE, FIRST_SELECTED, FOCUSED_MARK, wait_pages
from cases.drag_cases import NEAR_EDGE, RELEASE_AT_EDGE, RELEASE_OVER_MIDDLE
from cases.geometry import bottom, right
from cases.locators import Locators
from cases.window_button import WindowButton
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.mac_frame import BUTTON_ROOM
from desktop.mac_system import MacSystem
from desktop.window_frame import ROW_HEIGHT
from desktop.window_steps import click_window_button, controls, place, wait_for_window
from desktop.window_test_case import DRAG, MANY_TABS, WindowTestCase
from driver.desktop_target import DesktopTarget
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.session import Session
from driver.show_state import ShowState
from macos.mac_app_process import MacAppProcess
from macos.visible_area import read_screen_frame

# The most points between the middle of the buttons and that of the row of tabs.
LEVEL_ERROR = 1

# How far below the upper edge of a tab a test presses, where the title bar of macOS lies over the page.
TITLE_BAR_INSET = 4

# The middle of the green button in the title bar that macOS lays over a window in full screen while the pointer is at
# the top of the screen. The accessibility interface does not list that title bar with the window.
FULL_SCREEN_BUTTON = Point(62, 46)

# How far right of the left end of the plus a test double-clicks the empty part of the row.
EMPTY_DISTANCE = 100

# The seconds for which the window must stay as it is.
UNCHANGED_SECONDS = 1.5

# The steps in which a test drags a tab over the page. With the wait of the driver after each, this is about the pace of
# a hand.
TAB_DRAG_STEPS = 16


# The buttons and the title bar of macOS.
class SystemButtonTests(WindowTestCase):
    # The system and the driver, which are those of macOS here.
    system: MacSystem
    target: DesktopTarget[MacAppProcess]

    # Waits until the first tab lies beside a room of the width at the left of the window.
    def wait_for_tabs(self, session: Session, step: str, room: float) -> None:
        self.system.frame(self.target).wait_for_tabs(session, step, room)

    # Whether the green button of a window in full screen lies where a click reaches it, after a move of the pointer to
    # the point at the top of the screen.
    def shows_title_bar(self, session: Session, top: Point) -> bool:
        session.actions.move(top)
        return self.target.app.has_green_button_at(FULL_SCREEN_BUTTON)

    # Checks that the buttons of the system lie in the room that the page leaves them, level with the row of tabs, and
    # that no tab, button or text box lies under them.
    def check_system_buttons(self, session: Session) -> None:
        self.wait_for_layout(session)
        window = session.read_window().bounds
        locators = Locators(session.read_controls())
        buttons = [locators.window_button(button).bounds for button in WindowButton]
        self.assertGreater(min(button.left for button in buttons), window.left)
        self.assertLess(max(right(button) for button in buttons), window.left + BUTTON_ROOM)
        self.assertGreater(min(button.top for button in buttons), window.top)
        self.assertLess(max(bottom(button) for button in buttons), window.top + ROW_HEIGHT)

        for button in buttons:
            self.assertAlmostEqual(window.top + ROW_HEIGHT / 2, button.center.top, delta=LEVEL_ERROR)

        self.assertEqual([], locators.window_button_overlaps())

    # The green button gives the window the whole screen, where the system hides the buttons, the tabs take their room
    # and the page still has the keys. The pointer at the top of the screen shows the buttons again, which takes several
    # moves, as a hand makes them. The green one then ends the full screen, which gives the window its place and the
    # buttons their room back. The mouse sizes the window before, away from the Dock: macOS brings back the size from
    # the mouse, and not one from the accessibility interface, and cuts a window that reaches the Dock anew.
    def test_the_green_button_enters_and_leaves_full_screen(self) -> None:
        screen = read_screen_frame()

        with self.session() as session:
            self.wait_for_ui(session)
            self.make_room(session)
            self.check_edge_drag(session, (1, 1), DRAG)
            before = place(session.read_window())
            click_window_button(session, WindowButton.MAXIMIZE)
            wait_for_window(session, "click the green button", f"the window at {screen}",
                lambda window: window.bounds == screen)
            self.wait_for_tabs(session, "enter full screen", 0)
            self.add_tab(session)
            session.waits.wait_until("show the title bar", f"the green button at {FULL_SCREEN_BUTTON}",
                lambda: self.shows_title_bar(session, Point(screen.center.left, 0)), bool, WAIT_SECONDS)
            session.actions.click(FULL_SCREEN_BUTTON)
            wait_for_window(session, "click the green button again", f"the window at {before}",
                lambda window: place(window) == before)
            self.wait_for_tabs(session, "leave full screen", BUTTON_ROOM)
            self.check_system_buttons(session)

    # The buttons keep their place and nothing lies under them: in the started window, in the maximized one, and with
    # many tabs in one of the least width.
    def test_the_system_buttons_lie_in_the_room_beside_the_tabs(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.check_system_buttons(session)
            self.maximize(session)
            self.check_system_buttons(session)
            self.frame.double_click_move_area(session, self.scale)
            wait_for_window(session, "double-click the move area again", "a normal window",
                lambda window: window.show_state is ShowState.NORMAL)
            self.add_tabs(session, MANY_TABS)
            self.make_room(session)
            self.check_least_size(session, (1, 0))
            self.check_system_buttons(session)

    # Requires the window to stay at the bounds.
    def hold_window(self, session: Session, step: str, bounds: Rectangle) -> None:
        session.waits.hold(step, f"the window at {bounds}", session.read_window,
            lambda window: window.bounds == bounds, UNCHANGED_SECONDS)

    # Clicks the start, a point of a tab, and drags the tab from there to the end in small steps. The window stays at
    # the bounds while the button is down and after the release.
    def drag_tab(self, session: Session, start: Point, end: Point, bounds: Rectangle) -> None:
        session.actions.click(start)
        session.actions.press(start)

        for step in range(1, TAB_DRAG_STEPS + 1):
            share = step / TAB_DRAG_STEPS
            session.actions.move(Point(start.left + (end.left - start.left) * share,
                start.top + (end.top - start.top) * share))

        self.hold_window(session, "hold tab 1 over the page", bounds)
        session.actions.release()
        self.hold_window(session, "release tab 1 over the page", bounds)

    # A drag of a tab by its upper part, over which the title bar lies, docks the tab at the edge of the page, and one
    # by its middle brings it back. The window keeps its place during both. The test reads the controls from the start
    # of the app, because the window keeps its place without the button behind the page too when the first read comes
    # after the UI showed.
    def test_the_drag_of_a_tab_leaves_the_window_in_its_place(self) -> None:
        with self.session() as session:
            session.waits.wait_until("read the controls from the start", "a text box",
                lambda: controls(session, Role.TEXT_BOX), bool, START_SECONDS)
            steps = self.shared_steps(session)
            steps.prepare_tabs()
            window = session.read_window().bounds
            tab = steps.strip().tab(FIRST_TAB).bounds
            first_page = f"{FIRST_SELECTED}; {TAB_WORDS[FIRST_TAB]}{FOCUSED_MARK}"
            self.drag_tab(session, Point(tab.center.left, tab.top + TITLE_BAR_INSET),
                Point(window.left + NEAR_EDGE, window.center.top), window)
            wait_pages(steps, RELEASE_AT_EDGE, f"{first_page}{BESIDE}{TAB_WORDS[LAST_TAB]}")
            self.drag_tab(session, steps.strip().tab(FIRST_TAB).bounds.center, window.center, window)
            wait_pages(steps, RELEASE_OVER_MIDDLE, first_page)

    # The title bar over the page takes no press from the page: a drag from a tab and from the plus leaves the window in
    # its place, and the plus still adds a tab. A double click on the empty part of the row maximizes the window once.
    def test_the_title_bar_takes_no_press_from_the_tabs(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session)
            strip = Locators(session.read_controls()).strip()
            tabs = len(strip.tabs)

            for entry in (strip.tab(0), strip.plus):
                self.drag_by(session, Point(entry.bounds.center.left, entry.bounds.top + TITLE_BAR_INSET), DRAG, DRAG)
                self.hold_window(session, f"drag {entry}", before.bounds)

            self.assertEqual(tabs + 1, self.tab_count(session))
            plus = Locators(session.read_controls()).strip().plus.bounds
            session.actions.click(Point(plus.left + EMPTY_DISTANCE, plus.top + TITLE_BAR_INSET), count=2)
            self.frame.wait_for_maximized(session, "double-click the empty part of the row")
            session.waits.hold("double-click the empty part of the row", "the window maximized", session.read_window,
                lambda window: window.show_state is ShowState.MAXIMIZED, UNCHANGED_SECONDS)
