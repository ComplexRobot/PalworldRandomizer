# Live tests of the settings that the published desktop app keeps in a file. live_desktop.py runs them.
from pathlib import Path

from cases.case_context import CaseContext
from cases.damaged_settings import DAMAGED_FILE, DAMAGED_TEXT, DAMAGED_TITLE
from cases.date_cases import CHOSEN_CLOCK, choose_date_form, require_date_form, type_bad_format
from cases.language_cases import (LANGUAGE, choose_language, dropdown_and_button_show_the_same_language,
    open_language_list, require_language)
from desktop.desktop_test_case import DesktopTestCase
from desktop.kept_files import FILE_NAMES
from desktop.limits import START_SECONDS
from desktop.setup_texts import EMPTY_TITLE
from driver.app_data import settings_path
from driver.session import Session
from text_files import ENCODING

# The code of the language that the tests choose.
LANGUAGE_CODE = '"de"'

# The names that the file gives the order, the separator and the clock that the tests choose for dates.
DATE_FORM_NAMES = ('"DayMonthYear"', '"Hyphen"', '"TwentyFourHours"')

# A text that holds no settings.
DAMAGED_SETTINGS = "{"


# The settings. Each test starts with the paths of the two game files alone in them, with which the app opens the New
# Tab page.
class SettingsTests(DesktopTestCase):
    # Waits until the step left the file holding the saved value.
    def wait_until_saved(self, steps: CaseContext, step: str, settings: Path, saved: str) -> None:
        steps.wait(step, f"{saved} in {settings}", lambda: settings.read_text(ENCODING),
            lambda text: saved in text)

    # Chooses LANGUAGE in the list of the languages, and waits until the file holds it.
    def choose_language(self, session: Session, settings: Path) -> None:
        steps = self.shared_steps(session)
        open_language_list(steps)
        choose_language(steps)
        self.wait_until_saved(steps, f"click {LANGUAGE!r}", settings, LANGUAGE_CODE)

    # A chosen language is there after the end of the app, also when the next start follows at once.
    def test_the_next_start_has_the_chosen_language(self) -> None:
        settings = settings_path()

        with self.session() as session:
            self.choose_language(session, settings)

        with self.session() as session:
            require_language(self.shared_steps(session))

    # A chosen order, separator and clock each change the example of a date and are there at the next start. A date
    # format for file names that is not good gets a warning, and the next start has the good one from before.
    def test_the_next_start_has_the_chosen_form_of_dates(self) -> None:
        settings = settings_path()

        with self.session() as session:
            steps = self.shared_steps(session)
            choose_date_form(steps)

            for name in DATE_FORM_NAMES:
                self.wait_until_saved(steps, f"choose {CHOSEN_CLOCK!r}", settings, name)

            type_bad_format(steps)

        with self.session() as session:
            require_date_form(self.shared_steps(session))

    # The dropdown on the Settings page and the language button change the same language and both show it.
    def test_the_dropdown_and_the_language_button_show_the_same_language(self) -> None:
        with self.session() as session:
            dropdown_and_button_show_the_same_language(self.shared_steps(session))

    # An app that starts beside a running one has the language that the user chose there. The running one ends before
    # the test looks at the other, so that no window covers it.
    def test_an_app_beside_another_one_has_the_same_language(self) -> None:
        settings = settings_path()

        with self.session() as session:
            self.choose_language(session, settings)
            self.target = self.new_target()
            beside = self.shared_steps(self.enterContext(self.session()))

        require_language(beside)

    # An app with a damaged file of settings starts, tells the user and logs the error. It keeps the file until the
    # user changes a setting. The app then knows no game file either, so it opens Setup and has a message for each of
    # the two.
    def test_damaged_settings_show_a_message(self) -> None:
        settings = settings_path()
        settings.write_text(DAMAGED_SETTINGS, ENCODING)
        step = "start with damaged settings"

        with self.session() as session:
            session.waits.expect_error(DAMAGED_FILE)
            self.wait_for_shown(session)
            self.wait_for_messages(session, step,
                (DAMAGED_TITLE, *(EMPTY_TITLE.format(name) for name in FILE_NAMES.values())), DAMAGED_TEXT)
            session.waits.wait_for_expected_errors(step, START_SECONDS)
            self.assertEqual(DAMAGED_SETTINGS, settings.read_text(ENCODING))
