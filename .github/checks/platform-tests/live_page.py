# Live tests of the page of the published desktop app: typed text, the keys that edit it, the New Tab page, a panel, a
# long description, the licenses, the borders of a page, docking by the keys alone, the keys that a web view would act
# on itself and what a user drops on the page. live_desktop.py runs them.
import sys
from collections.abc import Callable

from cases.border_cases import dragging_a_border_changes_the_sizes
from cases.case_context import FIRST_TAB, CaseContext
from cases.category_cases import LICENSES, SETTINGS_TAB, clicked_button_keeps_the_keys, go_back_and_forward
from cases.docking_keys_cases import keys_alone_dock
from cases.drop_cases import drops_change_only_the_text_of_a_text_box
from cases.geometry import bottom, right
from cases.language_cases import language_list_keeps_the_keys
from cases.new_tab_page import FOUND_PAGE, PAGES, SEARCH
from cases.panel_cases import hidden_panel_opens_again
from cases.panel_move_cases import dragging_a_panel_moves_it
from cases.panel_page import CLICK_PAGE_BUTTON
from cases.randomizer_cases import clicks_open_and_cut_a_description
from cases.search_cases import TYPED, typing_needs_no_click
from cases.settings_page import CLICK_SETTINGS_BUTTON
from cases.shortcuts import COPY, MARK_ALL, PASTE
from cases.supplies import Supplies
from cases.window_button import WindowButton
from desktop.desktop_test_case import DesktopTestCase
from desktop.limits import WAIT_SECONDS
from desktop.window_steps import controls, window_button
from driver.app_data import APP_TITLE
from driver.control import Control
from driver.role import Role
from driver.session import Session
from driver.systems import MAC
from system_drag import SystemDrag

# The start of the line of a crate in the licenses.
LICENSED_CRATE = "\ntauri 2."

# The letters of the keys that reload, print and search the page in a browser, and a letter that a test types.
BROWSER_KEYS = "rpf"
LETTER = "x"

# The seconds in which the web view would act on those keys.
BROWSER_KEYS_SECONDS = 1.5

# The letter of the key that cuts a marked text.
CUT = "x"

# The most characters of a control's line in the message of a failed step.
LISTED_WIDTH = 200


# The page.
class PageTests(DesktopTestCase):
    # The buttons of the New Tab page, in their order, without the settings button above it, which has the name of one.
    def page_buttons(self, session: Session) -> list[Control]:
        row = window_button(session, WindowButton.CLOSE).bounds
        return [button for button in controls(session, Role.BUTTON) if button.name in PAGES
            and button.bounds.top >= bottom(row)]

    # Waits until the New Tab page holds the buttons of these names alone, and returns the buttons.
    def wait_for_pages(self, session: Session, step: str, names: list[str]) -> list[Control]:
        return session.waits.wait_until(step, f"the page buttons {names}", lambda: self.page_buttons(session),
            lambda buttons: [button.name for button in buttons] == names, WAIT_SECONDS)

    # Waits until the search box holds exactly the text.
    def wait_for_text(self, session: Session, step: str, text: str) -> None:
        self.wait_for_search_box(session, step, f"holding {text!r}", lambda box: box.value == text)

    # Waits until the window lists a control that accept takes, and returns the first one. A failure names every control
    # that the system lists instead.
    def wait_for_control(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        accepted, _ = session.waits.wait_until(step, expected, lambda: _accepted_and_listed(session, accept),
            lambda state: bool(state[0]), WAIT_SECONDS)
        return accepted[0]

    # A click gives the search box the keys, and typed text reaches it. The keys that edit text in the other apps of the
    # system cut that text and paste it again. They then copy a longer text and paste it twice, first in its own place:
    # the clipboard still holds the cut text, so that a key that copies nothing shows. On macOS those keys come from the
    # menu that the app gives the system.
    def test_the_keys_cut_copy_and_paste_the_typed_text(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.click_search_box(session)
            session.actions.type_text(TYPED)
            self.wait_for_text(session, f"type {TYPED!r}", TYPED)
            self.press_with_modifier(session, MARK_ALL, CUT)
            self.wait_for_text(session, "select and cut the text", "")
            self.press_with_modifier(session, PASTE)
            self.wait_for_text(session, "paste the cut text", TYPED)
            session.actions.type_text(LETTER)
            self.press_with_modifier(session, MARK_ALL, COPY, PASTE, PASTE)
            self.wait_for_text(session, "copy the longer text and paste it twice", (TYPED + LETTER) * 2)

    # The New Tab page offers every page of the app. A search keeps the page whose name holds it, and a click on its
    # button opens the page in the same tab, in the place of the New Tab page. The window keeps the title of the app.
    def test_a_page_opens_from_the_new_tab_page(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.wait_for_pages(session, "show the New Tab page", PAGES)
            self.click_search_box(session)
            session.actions.type_text(SEARCH)
            button, = self.wait_for_pages(session, f"type {SEARCH!r}", [FOUND_PAGE])
            session.actions.click(button.bounds.center)
            session.waits.wait_until(CLICK_PAGE_BUTTON, f"one tab named {FOUND_PAGE!r}",
                lambda: [tab.name for tab in controls(session, Role.TAB)], lambda names: names == [FOUND_PAGE],
                WAIT_SECONDS)
            self.assertEqual([], controls(session, Role.TEXT_BOX))
            self.assertEqual(APP_TITLE, session.read_window().title)

    # The button of a panel hides it to a strip. The key Space on the strip and a click on it open the panel again.
    def test_a_hidden_panel_opens_again(self) -> None:
        with self.session() as session:
            hidden_panel_opens_again(self.shared_steps(session))

    # A click on the button of a long description shows it whole, and a click on its text cuts it again.
    def test_a_click_opens_and_cuts_a_description(self) -> None:
        with self.session() as session:
            clicks_open_and_cut_a_description(self.shared_steps(session))

    # A drag of the header of a panel moves it to the other side of its page, and Escape ends such a drag without a
    # move.
    def test_a_drag_of_its_header_moves_a_panel(self) -> None:
        with self.session() as session:
            dragging_a_panel_moves_it(self.shared_steps(session))

    # On a Mac, selects the first tab and then the Settings tab again. macOS drops the page from its list of controls
    # after a click on Back, although the page still shows, and lists it again once its tab was selected anew.
    def list_page_again(self, steps: CaseContext) -> None:
        if sys.platform == MAC:
            steps.click_tab(FIRST_TAB)
            steps.click_tab(SETTINGS_TAB)

    # Requires that the clicked button of the history has the keys, and then has macOS list the page.
    def check_clicked_button(self, steps: CaseContext, name: str) -> None:
        clicked_button_keeps_the_keys(steps, name)
        self.list_page_again(steps)

    # The Settings page shows the licenses, those of the crates of the host among them, once the user opens their
    # category and the section in it, which lies at the right of the list of the categories. The buttons of the app then
    # go back to Setup and forward to the licenses. Each of them then leads to no further page and keeps the keys.
    def test_the_settings_page_shows_the_licenses(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            self.open_settings_page(session)
            category = self.wait_for_control(session, CLICK_SETTINGS_BUTTON, f"a category {LICENSES!r}",
                lambda control: control.role is Role.BUTTON and control.name == LICENSES)
            session.actions.click(category.bounds.center)
            section = self.wait_for_control(session, "click the category", f"a section {LICENSES!r}",
                lambda control: control.name == LICENSES and control.bounds.left >= right(category.bounds))
            session.actions.click(section.bounds.center)
            self.wait_for_control(session, "open the licenses", f"a text box holding {LICENSED_CRATE!r}",
                lambda control: control.role is Role.TEXT_BOX and LICENSED_CRATE in control.value)
            go_back_and_forward(steps, lambda name: self.check_clicked_button(steps, name))

    # A drag of the border beside a panel changes the sizes of the panel and the main part, and Escape brings them back.
    def test_dragging_a_border_changes_the_sizes_of_its_neighbors(self) -> None:
        with self.session() as session:
            dragging_a_border_changes_the_sizes(self.shared_steps(session))

    # The keys alone hide a panel, change its size and move it, and dock a tab and bring it back.
    def test_the_keys_alone_dock(self) -> None:
        with self.session() as session:
            keys_alone_dock(self.shared_steps(session))

    # The first page and each tab that a shortcut shows take typed text without a click.
    def test_typed_text_reaches_each_page_without_a_click(self) -> None:
        with self.session() as session:
            typing_needs_no_click(self.shared_steps(session), lambda: self.add_tab(session),
                lambda: session.actions.press_keys(self.system.traits.modifier, "1"))

    # Shift+Tab and Tab stay in the open language list, because the page cancels what the web view does with them.
    def test_the_page_cancels_a_key_that_the_web_view_acts_on(self) -> None:
        with self.session() as session:
            language_list_keeps_the_keys(self.shared_steps(session))

    # The keys with which a browser reloads, prints and searches a page do nothing: the tabs stay, and the search box
    # still has the keys and takes the next letter.
    def test_the_keys_of_the_web_view_do_nothing(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.add_tab(session)
            self.click_search_box(session)

            self.press_with_modifier(session, *BROWSER_KEYS)
            self.clock.sleep(BROWSER_KEYS_SECONDS)
            session.actions.press_keys(LETTER)
            self.wait_for_text(session, f"press the keys {BROWSER_KEYS!r} and then {LETTER!r}", LETTER)
            self.assertEqual(2, self.tab_count(session))

    # A file, a link and a text that the user drops change nothing but the text of a text box.
    def test_a_drop_changes_nothing_but_the_text_of_a_text_box(self) -> None:
        with self.session() as session:
            drag = SystemDrag(self.system.free_input_device(self.target), self.target.window_reader, self.clock)
            drops_change_only_the_text_of_a_text_box(self.shared_steps(session, Supplies(foreign_drag=drag)))


# The controls of the window that accept takes, and a line for each control that the system lists.
def _accepted_and_listed(session: Session, accept: Callable[[Control], bool]) -> tuple[list[Control], list[str]]:
    root = session.read_controls()
    return [control for control in root.walk() if accept(control)], [line[:LISTED_WIDTH] for line in root.outline(0)]
