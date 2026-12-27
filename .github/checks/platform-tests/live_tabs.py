# Live tests of the tab strip of the published desktop app: its tabs, its keys and the buttons at its end.
# live_desktop.py runs them.
import sys
import unittest

from cases.case_context import TAB_WORDS
from cases.category_cases import back_shortcut_acts_on_the_docked_page_in_use
from cases.docking_cases import menu_docks_a_tab_and_brings_it_back, pick_in_tab_menu
from cases.drag_cases import dragging_a_tab_docks_it_and_brings_it_back
from cases.entry_kind import EntryKind
from cases.geometry import bottom, right
from cases.new_tab_page import FOUND_PANEL
from cases.page_border_cases import dragging_a_border_changes_the_sizes_of_the_pages
from cases.panel_cases import HIDE_PANEL, open_panel
from cases.panel_page import buttons_named
from cases.search_cases import TYPED
from cases.shortcut_cases import tab_keys_work_in_turn
from cases.supplies import Supplies
from cases.tab_cases import (control_click_leaves_the_tab_open, double_click_on_a_close_button_closes_one_tab,
    drag_first_tab_after_second, dragging_a_tab_reorders_the_tabs, menu_of_a_tab_moves_it,
    middle_click_on_the_selected_tab_pastes_nothing, release_over_another_window_ends_the_drag, sweep_over_tabs)
from cases.window_cases import TOLERANCE, first_row_ends_with_the_buttons, strip_leaves_the_window_buttons_clear
from cases.window_edge import DOCK_ROWS, WindowEdge
from desktop.limits import WAIT_SECONDS
from desktop.window_steps import controls, place
from desktop.window_test_case import DRAG, LEAST_SIZE, WindowTestCase
from driver.control import Control
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.session import Session
from driver.systems import LINUX, MAC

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

    # A middle click on the selected tab closes it and pastes nothing into the page that shows then.
    @unittest.skipUnless(sys.platform == LINUX, "Only Linux pastes on a middle click.")
    def test_a_middle_click_on_the_selected_tab_pastes_nothing(self) -> None:
        with self.session() as session:
            middle_click_on_the_selected_tab_pastes_nothing(self.shared_steps(session))

    # A double-click on the X of a tab closes that tab alone and leaves the window as it is.
    def test_a_double_click_on_the_x_of_a_tab_closes_it_alone(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            before = session.read_window()
            double_click_on_a_close_button_closes_one_tab(steps)
            after = session.read_window()
            self.assertEqual((before.show_state, place(before)), (after.show_state, place(after)))

    # Two clicks right after each other on the X of the last tab and on that of its neighbor close both tabs. On a Mac,
    # a click with Control held on the X of that neighbor closes nothing before that.
    def test_fast_clicks_on_two_close_buttons_close_two_tabs(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            steps.prepare_tabs()
            control_click_leaves_the_tab_open(steps, 1)
            points = [tab.require_close_button().bounds.center for tab in reversed(steps.strip().tabs[1:])]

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

    # A drag of a tab to the left edge of the window docks the tab there, and one to the middle brings it back.
    def test_a_drag_docks_a_tab_and_brings_it_back(self) -> None:
        with self.session() as session:
            dragging_a_tab_docks_it_and_brings_it_back(self.shared_steps(session))

    # A right-click on a tab opens its menu, whose rows move the tab.
    def test_the_menu_of_a_tab_moves_it(self) -> None:
        with self.session() as session:
            menu_of_a_tab_moves_it(self.shared_steps(session))

    # The menu of a tab docks it at an edge of the window, where its page shows beside the other, and brings it back.
    def test_the_menu_of_a_tab_docks_it_and_brings_it_back(self) -> None:
        with self.session() as session:
            menu_docks_a_tab_and_brings_it_back(self.shared_steps(session))

    # A drag of the border between a docked page and the page beside it changes the sizes of both, Escape brings them
    # back, and the arrow keys move the border.
    def test_dragging_a_border_changes_the_sizes_of_the_pages(self) -> None:
        with self.session() as session:
            dragging_a_border_changes_the_sizes_of_the_pages(self.shared_steps(session))

    # A release outside the window ends the drag of a tab: no later move across the strip moves a tab. The window first
    # moves right and down, so that the screen has a point outside it, where its corner was. The drag of the tab follows
    # at once: under xfwm4, WebKitGTK sends the first press after a drag of the window as a move of the pointer, which
    # has to start the drag too. A click in between would take this press.
    def test_a_release_outside_the_window_ends_a_tab_drag(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            self.make_room(session)
            left, top, _, _ = place(session.read_window())
            steps.prepare_tabs()
            steps.click_tab(0)
            self.check_window_drag(session, DRAG, DRAG)
            drag_first_tab_after_second(steps)
            session.actions.move(Point(left + DRAG / 2, top + DRAG / 2))
            steps.wait("move out of the window at its upper left corner", "the dragged tab first", steps.strip,
                lambda strip: strip.selected_index == 0)
            session.actions.release()
            sweep_over_tabs(steps)

    # A release over another app's window ends the drag of a tab.
    def test_a_release_over_another_window_ends_a_tab_drag(self) -> None:
        with self.session() as session:
            supplies = Supplies(self.system.other_window())
            release_over_another_window_ends_the_drag(self.shared_steps(session, supplies))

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

            self.add_tabs(session, TABS_OVER_THE_WINDOW)
            window = session.read_window().bounds
            self.wait_for_search_box(session, "open more tabs than fit", f"{whole.height} high inside {window}",
                lambda box: abs(box.bounds.height - whole.height) <= TOLERANCE
                    and window.top <= box.bounds.top and bottom(box.bounds) <= bottom(window))
            session.actions.type_text(TYPED)
            self.wait_for_search_box(session, f"type {TYPED!r} without a click", f"holding {TYPED!r}",
                lambda box: box.value == TYPED)

    # The least window has no room for a docked page beside another, nor for a panel beside the main part of its page.
    # It shows the page in use alone, with a strip that opens the panel, and a click on the docked tab shows its page.
    def test_the_least_window_shows_a_panel_and_a_docked_page(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            steps.type_in_search(TYPED)
            steps.add_tab()
            open_panel(steps)
            dock_left = DOCK_ROWS[WindowEdge.LEFT]
            pick_in_tab_menu(steps, 0, dock_left)
            steps.wait(f"click {dock_left!r}", "the page of tab 1 beside that of tab 2",
                lambda: [box.value for box in controls(session, Role.TEXT_BOX)], lambda texts: texts == [TYPED])
            self.shrink_window(session)
            steps.wait("shrink the window", "the page of tab 2 alone", lambda: controls(session, Role.TEXT_BOX),
                lambda boxes: not boxes)
            strip = self.wait_for_button(session, "shrink the window", FOUND_PANEL)
            session.actions.click(strip.bounds.center)
            self.wait_for_button(session, "click the strip", HIDE_PANEL)
            steps.click_tab(0)
            window = session.read_window().bounds
            self.wait_for_search_box(session, "click the docked tab", f"holding {TYPED!r} inside {window}",
                lambda box: box.value == TYPED and lies_in(box.bounds, window))
            self.assertEqual([], buttons_named(steps, FOUND_PANEL, HIDE_PANEL))

    # Waits until the window holds exactly one button of the name, whole inside it, and returns the button.
    def wait_for_button(self, session: Session, step: str, name: str) -> Control:
        window = session.read_window().bounds
        return session.waits.wait_until(step, f"one button {name!r} inside {window}",
            lambda: [button for button in controls(session, Role.BUTTON) if button.name == name],
            lambda buttons: len(buttons) == 1 and lies_in(buttons[0].bounds, window), WAIT_SECONDS)[0]

    # The user docks a page with a history, clicks into it and goes back there by the shortcut for that, which leaves
    # the docked page alone while another one is in use.
    @unittest.skipIf(sys.platform == MAC, "macOS lists no page once the button Back is dimmed, see #644.")
    def test_the_shortcut_for_back_acts_on_the_docked_page_in_use(self) -> None:
        with self.session() as session:
            back_shortcut_acts_on_the_docked_page_in_use(self.shared_steps(session))

    # Gives the window its least size, by a drag of its lower right corner where the system does not place it so.
    def shrink_window(self, session: Session) -> None:
        self.make_room(session, LEAST_SIZE)

        if place(session.read_window())[2:] != LEAST_SIZE:
            self.check_least_size(session, (1, 1))

        self.wait_for_layout(session)

    # The language button and the settings button lie in the first row in this order, right of the plus. They end at the
    # room for the move area and the window buttons. On macOS, whose window buttons are at the left, they end at the
    # right edge of the window.
    def test_the_first_row_ends_with_the_language_and_the_settings_button(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            left, right = self.frame.row_ends(session, self.scale)
            top, bottom = self.frame.row_height(session)
            first_row_ends_with_the_buttons(steps, "show the UI", Rectangle(left, top, right - left, bottom - top))


# Whether the control lies whole inside the window, to within the rounding of its sides.
def lies_in(control: Rectangle, window: Rectangle) -> bool:
    return (window.left - control.left <= TOLERANCE and right(control) - right(window) <= TOLERANCE
        and window.top - control.top <= TOLERANCE and bottom(control) - bottom(window) <= TOLERANCE)
