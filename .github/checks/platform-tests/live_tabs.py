# Live tests of the tab strip of the published desktop app: its tabs, its keys and the buttons at its end.
# live_desktop.py runs them.
import sys
import unittest

from cases.case_context import TAB_WORDS
from cases.entry_kind import EntryKind
from cases.geometry import bottom, right
from cases.locators import Locators
from cases.shortcut_cases import tab_keys_work_in_turn
from cases.tab_cases import (double_click_on_a_close_button_closes_one_tab, drag_first_tab_after_second,
    dragging_a_tab_reorders_the_tabs, release_over_another_window_ends_the_drag, sweep_over_tabs)
from cases.window_cases import strip_leaves_the_window_buttons_clear
from desktop.window_steps import place
from desktop.window_test_case import DRAG, LEAST_SIZE, WindowTestCase, edge_point
from driver.point import Point
from driver.session import Session
from driver.systems import LINUX

# The names of the buttons at the end of the tab strip in their order, the space between the last one and the room for
# the move area and the window buttons, and how far a measured place may lie from the expected one.
STRIP_END = ["Language", "Settings"]
STRIP_END_SPACE = 8
TOLERANCE = 1

# The text that a test marks in a search box.
MARKED = "pal"

# How many tabs a test adds so that their rows alone are higher than the least window.
TABS_OVER_THE_WINDOW = 24


# The tabs and the row in which they lie.
class TabTests(WindowTestCase):
    # The system's modifier with T adds a tab, and with W closes it.
    def test_the_shortcuts_add_and_close_a_tab(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            before = self.tab_count(session)
            self.add_tab(session)
            session.actions.press_keys(self.system.traits.modifier, "w")
            self.wait_for_tab_count(session, "press the shortcut to close a tab", before)

    # A middle click on a tab closes it, and the shortcut for that brings it back in its place with its page. Each pair
    # of keys for the next and the previous tab then goes from tab to tab, past the last one to the first and back.
    def test_the_keys_bring_back_a_tab_and_go_from_tab_to_tab(self) -> None:
        with self.session() as session:
            tab_keys_work_in_turn(self.shared_steps(session))

    # A middle click on the selected tab closes it and pastes nothing into the search box of the page that shows then,
    # although Linux pastes the text marked last on a middle click. The text is marked in the page of the closed tab.
    @unittest.skipUnless(sys.platform == LINUX, "Only Linux pastes on a middle click.")
    def test_a_middle_click_on_the_selected_tab_pastes_nothing(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            steps.add_tab()
            steps.type_in_search(MARKED)
            session.actions.press_keys(self.system.traits.modifier, "a")
            steps.middle_click_tab(1)
            steps.settle("middle-click tab 2", "tab 1 selected, its search box empty", steps.snapshot,
                lambda snapshot: (snapshot.selected_index, snapshot.search_value) == (0, ""))

    # A double-click on the X of a tab closes that tab alone and leaves the window as it is.
    def test_a_double_click_on_the_x_of_a_tab_closes_it_alone(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            before = session.read_window()
            double_click_on_a_close_button_closes_one_tab(steps)
            after = session.read_window()
            self.assertEqual((before.show_state, place(before)), (after.show_state, place(after)))

    # Two clicks right after each other on the X of the last tab and on that of its neighbor close both tabs.
    def test_fast_clicks_on_two_close_buttons_close_two_tabs(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            steps.prepare_tabs()
            locators = steps.locators()
            points = [locators.close_button(tab).bounds.center for tab in reversed(locators.strip().tabs[1:])]

            for point in points:
                session.actions.click(point)

            steps.settle("click the X of tab 3 and of tab 2", "an Undo item in the place of both tabs", steps.strip,
                lambda strip: strip.kinds == (EntryKind.TAB, EntryKind.UNDO_ITEM, EntryKind.UNDO_ITEM, EntryKind.PLUS))

    # A click at the top edge of the maximized window selects the tab below it.
    def test_the_tabs_reach_the_top_edge_of_the_maximized_window(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            steps.prepare_tabs()
            window = self.maximize(session).bounds
            tab = steps.strip().tab(0).bounds
            session.actions.click(Point(tab.center.left, window.top + self.system.traits.top_inset))
            steps.wait_selected("click the top edge above tab 1", 0, TAB_WORDS[0])

    # A drag moves a tab while the button is held, and the tab stays at its new place with its page.
    def test_a_drag_reorders_the_tabs(self) -> None:
        with self.session() as session:
            dragging_a_tab_reorders_the_tabs(self.shared_steps(session))

    # A release outside the window ends the drag of a tab: no later move across the strip moves a tab. The window first
    # moves right and down, so that the screen has a point outside it, where its corner was.
    def test_a_release_outside_the_window_ends_a_tab_drag(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            self.make_room(session)
            left, top, _, _ = place(session.read_window())
            self.check_window_drag(session, DRAG, DRAG)
            steps.prepare_tabs()
            steps.click_tab(0)
            drag_first_tab_after_second(steps)
            session.actions.move(Point(left + DRAG / 2, top + DRAG / 2))
            session.actions.release()
            sweep_over_tabs(steps)

    # A release over another app's window ends the drag of a tab.
    def test_a_release_over_another_window_ends_a_tab_drag(self) -> None:
        with self.session() as session:
            release_over_another_window_ends_the_drag(self.shared_steps(session, self.system.other_window()))

    # Tabs that do not fit wrap onto a second row, and none covers a window button.
    def test_wrapped_tabs_leave_the_window_buttons_clear(self) -> None:
        with self.session() as session:
            strip_leaves_the_window_buttons_clear(self.shared_steps(session))

    # In the least window, more rows of tabs than fit push the page out of the window. The shortcut for a new tab then
    # scrolls the window to the page of that tab: its search box, whole as before, lies inside the window and takes
    # typed text.
    def test_a_new_tab_under_many_rows_shows_its_page(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.shrink_window(session)
            whole = self.wait_for_search_box(session, "shrink the window", "with the keys",
                lambda box: box.focused).bounds

            for _ in range(TABS_OVER_THE_WINDOW):
                session.actions.press_keys(self.system.traits.modifier, "t")

            self.wait_for_tab_count(session, "press the shortcut for a new tab", TABS_OVER_THE_WINDOW + 1)
            window = session.read_window().bounds
            self.wait_for_search_box(session, "open more tabs than fit", f"{whole.height} high inside {window}",
                lambda box: abs(box.bounds.height - whole.height) <= TOLERANCE
                    and window.top <= box.bounds.top and bottom(box.bounds) <= bottom(window))
            session.actions.type_text(MARKED)
            self.wait_for_search_box(session, f"type {MARKED!r} without a click", f"holding {MARKED!r}",
                lambda box: box.value == MARKED)

    # Gives the window its least size, by a drag of its lower right corner where the system does not place it so.
    def shrink_window(self, session: Session) -> None:
        self.make_room(session, LEAST_SIZE)
        window = place(session.read_window())
        _, _, width, height = window
        right_by, down_by = LEAST_SIZE[0] - width, LEAST_SIZE[1] - height

        if (right_by, down_by) != (0, 0):
            self.check_drag(session, "the lower right corner", edge_point(window, (1, 1)), right_by, down_by,
                (0, 0, right_by, down_by), self.system.traits.edge_hold)

        self.wait_for_layout(session)

    # The language button and the settings button lie in the first row in this order, right of the plus. They end at the
    # room for the move area and the window buttons. On macOS, whose window buttons are at the left, they end at the
    # right edge of the window.
    def test_the_first_row_ends_with_the_language_and_the_settings_button(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            plus = Locators(session.read_controls()).strip().plus.bounds
            buttons = self.strip_end(session)
            language, settings = (button.bounds for button in buttons)
            _, room_end = self.system.frame.row_ends(session, self.scale)
            top, end = self.system.frame.row_height(session)
            self.assertEqual(STRIP_END, [button.name for button in buttons])
            self.assertLess(right(plus), language.left)
            self.assertLessEqual(right(language), settings.left)
            self.assertAlmostEqual(room_end - STRIP_END_SPACE, right(settings), delta=TOLERANCE)

            for bounds in (language, settings):
                self.assertGreaterEqual(bounds.top, top)
                self.assertLessEqual(bottom(bounds), end)
