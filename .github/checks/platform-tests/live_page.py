# Live tests of the page of the published desktop app: typed text, the New Tab page, the licenses, the keys that a web
# view would act on itself and what a user drops on the page. live_desktop.py runs them.
import tempfile
from pathlib import Path

from cases.geometry import bottom
from cases.new_tab_page import FOUND_PAGE, PAGES, SEARCH
from cases.window_button import WindowButton
from desktop.desktop_test_case import DesktopTestCase
from desktop.limits import WAIT_SECONDS
from desktop.window_steps import TITLE, controls, window_button
from desktop.window_test_case import REST_SECONDS, drag
from drag_source import ADDRESS, SIZE, TEXT, DragSource
from driver.control import Control
from driver.input_actions import InputActions
from driver.key import Key
from driver.point import Point
from driver.role import Role
from driver.session import Session
from driver.step_failure import StepFailure

TYPED = "pal"

# The name of the section with the licenses on the Settings page, and the start of the line of a crate in them.
LICENSES = "Licenses"
LICENSED_CRATE = "\ntauri 2."

# The letters of the keys that reload, print and search the page in a browser, and the one that a test types then.
BROWSER_KEYS = "rpf"
LETTER = "x"

# What the tests drop on the window beside a file, the distance that keeps the drag and the drop clear of the edges of
# the window, the pixels by which the end of a drag may miss the place of the drop, and the seconds for which the page
# then stays as it is.
LINK = "https://example.com/"
DROP_INSET = 20
DROP_ERROR = 1
DROPPED_SECONDS = 3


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

    # The controls with the keys that hold no other control with the keys.
    def focused(self, session: Session) -> list[Control]:
        return [control for control in session.read_controls().walk()
            if control.focused and not any(held.focused for held in list(control.walk())[1:])]

    # Drags the value of the kind from the window of another program over the lower left corner of the app's window, and
    # drops it at the point. Fails when no drag ends there.
    def drop(self, session: Session, kind: str, value: str, end: Point) -> None:
        window = session.read_window().bounds
        corner = Point(window.left + DROP_INSET, bottom(window) - DROP_INSET - SIZE)
        actions = InputActions(self.system.free_input_device(self.target), self.target.window_reader)

        with DragSource(kind, value, corner) as source:
            start = source.start
            drag(actions, self.clock, start, end.left - start.left, end.top - start.top, 0, REST_SECONDS)
            found = source.drag_end()

        if max(abs(found.left - end.left), abs(found.top - end.top)) > DROP_ERROR:
            raise StepFailure(f"drag {value!r} to {end}", "a drag that ends there", f"one that ended at {found}")

    # The first page has the keys right after the start, in its search box.
    def test_typed_text_reaches_the_first_page_without_a_click(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.wait_for_search_box(session, "start the app", "with the keys", lambda box: box.focused)
            session.actions.type_text(TYPED)
            self.wait_for_search_box(session, f"type {TYPED!r} without a click", f"holding {TYPED!r}",
                lambda box: box.value == TYPED)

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

    # A tab that a shortcut shows has the keys at once: a new one in its empty search box, and an earlier one where the
    # user left the caret.
    def test_typed_text_reaches_the_page_that_a_shortcut_shows(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.click_search_box(session)
            session.actions.type_text(TYPED)
            session.actions.press_keys(Key.LEFT)
            caret = len(TYPED) - 1
            self.wait_for_search_box(session, "press Left", "with the caret one character back",
                lambda box: (box.value, box.caret) == (TYPED, caret))
            self.add_tab(session)
            self.wait_for_search_box(session, "press the shortcut for a new tab", "with the keys and without text",
                lambda box: box.focused and box.value == "")
            session.actions.type_text(SEARCH)
            self.wait_for_search_box(session, f"type {SEARCH!r} without a click", f"holding {SEARCH!r}",
                lambda box: box.value == SEARCH)
            session.actions.press_keys(self.system.traits.modifier, "1")
            self.wait_for_search_box(session, "press the shortcut for the first tab",
                f"with the keys, holding {TYPED!r} with the caret one character back",
                lambda box: (box.focused, box.value, box.caret) == (True, TYPED, caret))
            session.actions.type_text(TYPED)
            typed = TYPED[:caret] + TYPED + TYPED[caret:]
            self.wait_for_search_box(session, f"type {TYPED!r} without a click", f"holding {typed!r}",
                lambda box: box.value == typed)

    # Shift+Tab in the open language list moves the keys from the first row to the last. The web view's own action
    # would move them out of the list, and the app acts on the key only when the page canceled that action.
    def test_the_page_cancels_a_key_that_the_web_view_acts_on(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            button, _ = self.strip_end(session)
            session.actions.click(button.bounds.center)
            first, = session.waits.wait_until("open the language list", "one row with the keys below the button",
                lambda: self.focused(session), lambda rows: len(rows) == 1 and rows[0].bounds.top >=
                    bottom(button.bounds) and rows[0].role is not Role.TEXT_BOX, WAIT_SECONDS)
            session.actions.press_keys(Key.SHIFT, Key.TAB)
            session.waits.wait_until("press Shift+Tab", "a row under the first with the keys",
                lambda: self.focused(session), lambda rows: len(rows) == 1 and rows[0].bounds.top > first.bounds.top
                    and rows[0].bounds.left == first.bounds.left, WAIT_SECONDS)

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

    # A file, a link and a text that the user drops on the page change nothing, nor does a file on the search box. Each
    # drag ends where the test drops it. The search box takes a text.
    def test_a_drop_changes_nothing_but_the_text_of_a_text_box(self) -> None:
        with tempfile.TemporaryDirectory() as folder, self.session() as session:
            file = Path(folder).resolve() / "Dropped.html"
            file.write_text("<!DOCTYPE html><title>Dropped</title><p>Dropped</p>")
            self.wait_for_ui(session)
            window = session.read_window().bounds
            page = Point(window.center.left, bottom(window) - 3 * DROP_INSET)
            box = controls(session, Role.TEXT_BOX)[0].bounds.center

            for kind, value, end in ((ADDRESS, file.as_uri(), page), (ADDRESS, file.as_uri(), box),
                (ADDRESS, LINK, page), (TEXT, LINK, page)):
                self.drop(session, kind, value, end)

            session.waits.hold("drop a file, a link and a text", "one tab and an empty search box",
                lambda: (self.tab_count(session), [found.value for found in controls(session, Role.TEXT_BOX)]),
                lambda state: state == (1, [""]), DROPPED_SECONDS)
            self.drop(session, TEXT, TYPED, box)
            self.wait_for_search_box(session, f"drop {TYPED!r} on the search box", f"holding {TYPED!r}",
                lambda box: box.value == TYPED)
