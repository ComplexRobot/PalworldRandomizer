# Live tests of the buttons and the title bar of macOS over the page of the published desktop app. live_desktop.py runs
# them.
from cases.geometry import bottom, right
from cases.locators import Locators
from cases.window_button import WindowButton
from desktop.limits import WAIT_SECONDS
from desktop.mac_frame import BUTTON_ROOM
from desktop.mac_system import MacSystem
from desktop.window_frame import ROW_HEIGHT
from desktop.window_steps import click_window_button, place, wait_for_window
from desktop.window_test_case import DRAG, MANY_TABS, WindowTestCase
from driver.desktop_target import DesktopTarget
from driver.point import Point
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
            session.actions.click(self.move_area(session), count=2)
            wait_for_window(session, "double-click the move area again", "a normal window",
                lambda window: window.show_state is ShowState.NORMAL)
            self.add_tabs(session, MANY_TABS)
            self.make_room(session)
            self.check_least_size(session, (1, 0))
            self.check_system_buttons(session)

    # The title bar over the page takes no press from the page: a drag from a tab and from the plus leaves the window in
    # its place, and the plus still adds a tab. A double click on the empty part of the row maximizes the window once.
    def test_the_title_bar_takes_no_press_from_the_tabs(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session)
            strip = Locators(session.read_controls()).strip()
            tabs = len(strip.tabs)

            for entry in (strip.tab(0), strip.plus):
                self.drag_by(session, Point(entry.bounds.center.left, entry.bounds.top + TITLE_BAR_INSET), DRAG, DRAG)
                session.waits.hold(f"drag {entry}", f"the window at {before.bounds}", session.read_window,
                    lambda window: window.bounds == before.bounds, UNCHANGED_SECONDS)

            self.assertEqual(tabs + 1, self.tab_count(session))
            plus = Locators(session.read_controls()).strip().plus.bounds
            session.actions.click(Point(plus.left + EMPTY_DISTANCE, plus.top + TITLE_BAR_INSET), count=2)
            self.frame.wait_for_maximized(session, "double-click the empty part of the row")
            session.waits.hold("double-click the empty part of the row", "the window maximized", session.read_window,
                lambda window: window.show_state is ShowState.MAXIMIZED, UNCHANGED_SECONDS)
