# Live tests of Setup in the published desktop app: the message of a warning under the pointer, and the way to the last
# control in the least window. live_desktop.py runs them.
from cases.date_cases import FIRST_NAME, MARK_ALL, NAME_LABEL
from cases.geometry import bottom
from cases.settings_page import open_settings_page, scroll_to_text_box
from cases.supplies import Supplies
from cases.warning_cases import resting_on_a_warning_shows_its_message
from desktop.window_test_case import WindowTestCase
from driver.role import Role
from driver.screen_picture import take_picture

# The roles of the controls that a user of Setup acts on.
CONTROL_ROLES = (Role.BUTTON, Role.TEXT_BOX, Role.COMBO_BOX)

# The keys that copy a marked text and paste it, beside the modifier of the system.
COPY, PASTE = "c", "v"


# The category Setup of the Settings page.
class SetupTests(WindowTestCase):
    # The whole message of a warning shows while the pointer rests on its icon.
    def test_resting_on_a_warning_shows_its_message(self) -> None:
        with self.session() as session:
            resting_on_a_warning_shows_its_message(self.shared_steps(session, Supplies(take_picture=take_picture)))

    # In the least window, the wheel brings the last control of Setup whole into view. It is the example of a file name,
    # which the user can only read and copy, so the test copies it and pastes it into the search box of a new tab.
    def test_the_least_window_reaches_the_last_control(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            self.shrink_window(session)
            open_settings_page(steps)
            example = scroll_to_text_box(steps, NAME_LABEL)
            self.assertEqual([], [control.name for control in session.read_controls().walk()
                if control.role in CONTROL_ROLES and control.bounds.top >= bottom(example.bounds)],
                "the controls below the last one of Setup")
            session.actions.click(example.bounds.center)
            steps.wait("click the example of a file name", "the example with the keys",
                lambda: steps.locators().text_box(NAME_LABEL).focused, bool)

            for key in (MARK_ALL, COPY):
                session.actions.press_keys(self.system.traits.modifier, key)

            self.add_tab(session)
            self.wait_for_search_box(session, "open a new tab", "with the keys", lambda box: box.focused)
            session.actions.press_keys(self.system.traits.modifier, PASTE)
            self.wait_for_search_box(session, "paste the example", f"holding {FIRST_NAME!r}",
                lambda box: box.value == FIRST_NAME)
