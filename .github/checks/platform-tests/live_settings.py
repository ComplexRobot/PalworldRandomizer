# Live tests of the settings that the published desktop app keeps in a file. live_desktop.py runs them.
import sys
from pathlib import Path

from cases.case_context import CaseContext
from cases.damaged_settings import DAMAGED_FILE, DAMAGED_TEXT, DAMAGED_TITLE
from cases.date_cases import CHOSEN_ORDER, choose_date_order, require_date_order, type_bad_format
from cases.language_cases import (LANGUAGE, choose_language, dropdown_and_button_show_the_same_language,
    open_language_list, require_language)
from desktop.desktop_test_case import DesktopTestCase
from desktop.limits import START_SECONDS, WAIT_SECONDS
from driver.app_data import app_data_folder
from driver.session import Session
from driver.systems import LINUX

ENCODING = "utf-8"

# The name of the file in which the app keeps its settings.
SETTINGS_FILE = "Setup.json"

# The code of the language that the tests choose.
LANGUAGE_CODE = '"de"'

# The name that the file gives the order of dates that the tests choose.
ORDER_NAME = '"DayMonthYear"'

# A text that holds no settings, and the name of the button that closes the message about it.
DAMAGED_SETTINGS = "{"
CLOSE_MESSAGE = "Close notification"


# The settings.
class SettingsTests(DesktopTestCase):
    # The file in which the app keeps its settings, and which is missing as before a first start. Removes it after the
    # test too.
    def missing_settings(self) -> Path:
        folder = app_data_folder() / "Config"
        self.remove_folder(folder)
        return folder / SETTINGS_FILE

    # Waits until the step left the file holding the saved value.
    def wait_until_saved(self, steps: CaseContext, step: str, settings: Path, saved: str) -> None:
        steps.wait(step, f"{saved} in {settings}", lambda: settings.read_text(ENCODING) if settings.exists() else "",
            lambda text: saved in text)

    # Chooses LANGUAGE in the list of the languages, and waits until the file holds it.
    def choose_language(self, session: Session, settings: Path) -> None:
        steps = self.shared_steps(session)
        open_language_list(steps)
        choose_language(steps)
        self.wait_until_saved(steps, f"click {LANGUAGE!r}", settings, LANGUAGE_CODE)

    # A chosen language is there after the end of the app, also when the next start follows at once.
    def test_the_next_start_has_the_chosen_language(self) -> None:
        settings = self.missing_settings()

        with self.session() as session:
            self.choose_language(session, settings)

        with self.session() as session:
            require_language(self.shared_steps(session))

    # A chosen order of dates changes the example and is there at the next start. A date format for file names that is
    # not good gets a warning, and the next start has the good one from before.
    def test_the_next_start_has_the_chosen_order_of_dates(self) -> None:
        settings = self.missing_settings()

        with self.session() as session:
            steps = self.shared_steps(session)
            choose_date_order(steps)
            self.wait_until_saved(steps, f"choose {CHOSEN_ORDER!r}", settings, ORDER_NAME)
            type_bad_format(steps)

        with self.session() as session:
            require_date_order(self.shared_steps(session))

    # The dropdown on the Settings page and the language button change the same language and both show it.
    def test_the_dropdown_and_the_language_button_show_the_same_language(self) -> None:
        self.missing_settings()

        with self.session() as session:
            dropdown_and_button_show_the_same_language(self.shared_steps(session))

    # An app that starts beside a running one has the language that the user chose there. The running one ends before
    # the test looks at the other, so that no window covers it.
    def test_an_app_beside_another_one_has_the_same_language(self) -> None:
        settings = self.missing_settings()

        with self.session() as session:
            self.choose_language(session, settings)
            self.target = self.new_target()
            beside = self.shared_steps(self.enterContext(self.session()))

        require_language(beside)

    # An app with a damaged file of settings starts, tells the user and logs the error. It keeps the file until the
    # user changes a setting. WebKitGTK lists no text of the message, so on Linux only its button tells of it.
    def test_damaged_settings_show_a_message(self) -> None:
        settings = self.missing_settings()
        settings.parent.mkdir(parents=True)
        settings.write_text(DAMAGED_SETTINGS, ENCODING)
        expected = {CLOSE_MESSAGE, *([] if sys.platform == LINUX else [DAMAGED_TITLE, DAMAGED_TEXT])}

        with self.session() as session:
            session.waits.expect_error(DAMAGED_FILE)
            self.wait_for_ui(session)
            session.waits.wait_until("start with damaged settings", f"the controls {expected}",
                lambda: {control.name for control in session.read_controls().walk()}, expected.issubset, WAIT_SECONDS)
            session.waits.wait_for_expected_errors("start with damaged settings", START_SECONDS)
            self.assertEqual(DAMAGED_SETTINGS, settings.read_text(ENCODING))
