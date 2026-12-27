# Live tests of the docked tabs of the published desktop app: their pages, the borders between these and the least
# window. live_desktop.py runs them.
import sys
import unittest

from cases.case_context import FIRST_TAB, CaseContext
from cases.category_cases import back_shortcut_acts_on_the_docked_page_in_use
from cases.docking_cases import menu_docks_a_tab_and_brings_it_back
from cases.drag_cases import dragging_a_tab_docks_it_and_brings_it_back
from cases.geometry import lies_in
from cases.new_tab_page import FOUND_PANEL
from cases.page_border_cases import dragging_a_border_changes_the_sizes_of_the_pages
from cases.panel_cases import HIDE_PANEL, open_panel
from cases.search_cases import TYPED
from cases.tab_menu import pick_in_tab_menu
from cases.window_cases import TOLERANCE
from cases.window_edge import DOCK_ROWS, WindowEdge
from desktop.window_steps import controls
from desktop.window_test_case import SHRINK_WINDOW, WindowTestCase
from driver.control import Control
from driver.role import Role
from driver.systems import MAC


# The docked tabs and their pages.
class DockingTests(WindowTestCase):
    # A drag of a tab to the left edge of the window docks the tab there, and one to the middle brings it back.
    def test_a_drag_docks_a_tab_and_brings_it_back(self) -> None:
        with self.session() as session:
            dragging_a_tab_docks_it_and_brings_it_back(self.shared_steps(session))

    # The menu of a tab docks it at an edge of the window, where its page shows beside the other, and brings it back.
    def test_the_menu_of_a_tab_docks_it_and_brings_it_back(self) -> None:
        with self.session() as session:
            menu_docks_a_tab_and_brings_it_back(self.shared_steps(session))

    # A drag of the border between a docked page and the page beside it changes the sizes of both, Escape brings them
    # back, and the arrow keys move the border.
    def test_dragging_a_border_changes_the_sizes_of_the_pages(self) -> None:
        with self.session() as session:
            dragging_a_border_changes_the_sizes_of_the_pages(self.shared_steps(session))

    # The least window has no room for a docked page beside another, nor for a panel beside the main part of its page.
    # It shows the page in use alone, with a strip that opens the panel, and a click on the docked tab shows its page.
    def test_the_least_window_shows_a_panel_and_a_docked_page(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            steps.type_in_search(TYPED)
            steps.add_tab()
            open_panel(steps)
            dock_left = DOCK_ROWS[WindowEdge.LEFT]
            pick_in_tab_menu(steps, FIRST_TAB, dock_left)
            steps.wait(f"click {dock_left!r}", "the page of tab 1 beside that of tab 2",
                lambda: [box.value for box in controls(session, Role.TEXT_BOX)], lambda texts: texts == [TYPED])
            self.shrink_window(session)
            steps.wait(SHRINK_WINDOW, "the page of tab 2 alone", lambda: controls(session, Role.TEXT_BOX),
                lambda boxes: not boxes)
            strip = self.wait_for_button(steps, SHRINK_WINDOW, FOUND_PANEL)
            session.actions.click(strip.bounds.center)
            self.wait_for_button(steps, "click the strip", HIDE_PANEL)
            steps.click_tab(FIRST_TAB)
            window = session.read_window().bounds
            self.wait_for_search_box(session, "click the docked tab", f"holding {TYPED!r} inside {window}",
                lambda box: box.value == TYPED and lies_in(box.bounds, window, TOLERANCE))
            self.assertEqual([], steps.locators().buttons(FOUND_PANEL, HIDE_PANEL))

    # Waits until the window holds exactly one button of the name, whole inside it, and returns the button.
    def wait_for_button(self, steps: CaseContext, step: str, name: str) -> Control:
        window = steps.window().bounds
        return steps.wait(step, f"one button {name!r} inside {window}", lambda: steps.locators().buttons(name),
            lambda buttons: len(buttons) == 1 and lies_in(buttons[0].bounds, window, TOLERANCE))[0]

    # The user docks a page with a history, clicks into it and goes back there by the shortcut for that, which leaves
    # the docked page alone while another one is in use.
    @unittest.skipIf(sys.platform == MAC, "macOS lists no page once the button Back is dimmed, see #644.")
    def test_the_shortcut_for_back_acts_on_the_docked_page_in_use(self) -> None:
        with self.session() as session:
            back_shortcut_acts_on_the_docked_page_in_use(self.shared_steps(session))
