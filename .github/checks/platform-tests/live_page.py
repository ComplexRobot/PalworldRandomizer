# Live tests of the page of the published desktop app: typed text, the New Tab page, the licenses, the keys that a web
# view would act on itself and what a user drops on the page. live_desktop.py runs them.
from cases.drop_cases import drops_change_only_the_text_of_a_text_box
from cases.geometry import bottom
from cases.language_cases import language_list_keeps_the_keys
from cases.new_tab_page import FOUND_PAGE, PAGES, SEARCH
from cases.search_cases import TYPED, typing_needs_no_click
from cases.supplies import Supplies
from cases.window_button import WindowButton
from desktop.desktop_test_case import DesktopTestCase
from desktop.limits import WAIT_SECONDS
from desktop.window_steps import TITLE, controls, window_button
from desktop.window_test_case import REST_SECONDS
from driver.control import Control
from driver.key import Key
from driver.role import Role
from driver.session import Session
from system_drag import SystemDrag

# The name of the section with the licenses on the Settings page, and the start of the line of a crate in them.
LICENSES = "Licenses"
LICENSED_CRATE = "\ntauri 2."

# The letters of the keys that reload, print and search the page in a browser, and the one that a test types then.
BROWSER_KEYS = "rpf"
LETTER = "x"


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

    # The search box is empty at first. A click gives it the keys, typed text reaches it with the caret after the text,
    # and Left moves the caret.
    def test_a_click_typed_text_and_keys_reach_the_search_box(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.click_search_box(session)
            session.actions.type_text(TYPED)
            self.wait_for_search_box(session, f"type {TYPED!r}", f"holding {TYPED!r} with the caret after it",
                lambda box: (box.value, box.caret) == (TYPED, len(TYPED)))
            session.actions.press_keys(Key.LEFT)
            self.wait_for_search_box(session, "press Left", "with the caret one character back",
                lambda box: (box.value, box.caret) == (TYPED, len(TYPED) - 1))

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
            session.waits.wait_until("click the page button", f"one tab named {FOUND_PAGE!r}",
                lambda: [tab.name for tab in controls(session, Role.TAB)], lambda names: names == [FOUND_PAGE],
                WAIT_SECONDS)
            self.assertEqual([], controls(session, Role.TEXT_BOX))
            self.assertEqual(TITLE, session.read_window().title)

    # The Settings page shows the licenses, those of the crates of the host among them, once the user opens their
    # section.
    def test_the_settings_page_shows_the_licenses(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            _, settings = self.strip_end(session)
            session.actions.click(settings.bounds.center)
            section = self.wait_for_control(session, "click the settings button", f"a section {LICENSES!r}",
                lambda control: control.name == LICENSES)
            session.actions.click(section.bounds.center)
            self.wait_for_control(session, "open the licenses", f"a text box holding {LICENSED_CRATE!r}",
                lambda control: control.role is Role.TEXT_BOX and LICENSED_CRATE in control.value)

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

            for key in BROWSER_KEYS:
                session.actions.press_keys(self.system.traits.modifier, key)

            self.clock.sleep(REST_SECONDS)
            session.actions.press_keys(LETTER)
            self.wait_for_search_box(session, f"press the keys {BROWSER_KEYS!r} and then {LETTER!r}",
                f"holding {LETTER!r}", lambda box: box.value == LETTER)
            self.assertEqual(2, self.tab_count(session))

    # A file, a link and a text that the user drops change nothing but the text of a text box.
    def test_a_drop_changes_nothing_but_the_text_of_a_text_box(self) -> None:
        with self.session() as session:
            drag = SystemDrag(self.system.free_input_device(self.target), self.target.window_reader, self.clock)
            drops_change_only_the_text_of_a_text_box(self.shared_steps(session, Supplies(foreign_drag=drag)))
