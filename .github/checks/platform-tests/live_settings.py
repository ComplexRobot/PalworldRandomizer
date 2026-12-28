# Live tests of the settings that the published desktop app keeps in a file. live_desktop.py runs them.
from pathlib import Path

from cases.case_context import CaseContext
from cases.damaged_settings import DAMAGED_FILE, DAMAGED_SETTINGS, DAMAGED_TEXT, DAMAGED_TITLE
from cases.date_cases import (CHOSEN_CLOCK, CLOCK_LABEL, SAME_AS_LANGUAGE, choose_date_form, require_date_form,
    return_to_the_clock_of_the_language, type_bad_format)
from cases.language_cases import (LANGUAGE, choose_language, dropdown_and_button_show_the_same_language,
    open_language_list, require_language)
from cases.randomizer_cases import AUTO_RESTORE
from cases.settings_page import CLICK_SETTINGS_BUTTON, open_settings_page, wait_for_dropdown
from desktop.kept_files import FILE_NAMES
from desktop.limits import START_SECONDS
from desktop.randomizer_steps import require_switch
from desktop.randomizer_test_case import CHOSEN_SEED, FIRST_SEED, SEED_NAME, VALUES_NAME, RandomizerTestCase
from desktop.replaced_file import read_replaced_file
from desktop.setup_texts import EMPTY_TITLE
from driver.app_data import settings_path
from driver.session import Session
from text_files import ENCODING

# The code of the language that the tests choose.
LANGUAGE_CODE = '"de"'

# The names that the file gives the order, the separator and the clock that the tests choose for dates.
DATE_FORM_NAMES = ('"DayMonthYear"', '"Hyphen"', '"TwentyFourHours"')

# What the file holds for a clock that follows the language again.
LANGUAGE_CLOCK = '"Clock": null'


# The settings. Each test starts with the paths of the two game files alone in them, with which the app opens the New
# Tab page. The test of the form of dates and of the randomizer adds the version of the game.
class SettingsTests(RandomizerTestCase):
    # Waits until the step left the file holding the saved value.
    def wait_until_saved(self, steps: CaseContext, step: str, settings: Path, saved: str) -> None:
        steps.wait(step, f"{saved} in {settings}", lambda: read_replaced_file(settings),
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

    # Changes a number and a switch of the randomizer, which are on the disk as soon as the page shows them. The file
    # with the other settings still holds the bytes that it held before the start.
    def change_randomizer(self, session: Session, steps: CaseContext, others: bytes) -> None:
        self.save_seed_lock(session, steps, True)
        self.save_seed(session, steps, CHOSEN_SEED)
        self.assertEqual(others, settings_path().read_bytes())

    # Chooses an order, a separator and a clock, each of which changes the example of a date, and waits until the file
    # holds them. Then types a date format for file names that is not good, which gets a warning.
    def change_date_form(self, steps: CaseContext) -> None:
        choose_date_form(steps)

        for name in DATE_FORM_NAMES:
            self.wait_until_saved(steps, f"choose {CHOSEN_CLOCK!r}", settings_path(), name)

        type_bad_format(steps)

    # Has the clock follow the language again, and waits until the file holds this.
    def return_to_the_clock_of_the_language(self, steps: CaseContext) -> None:
        return_to_the_clock_of_the_language(steps)
        self.wait_until_saved(steps, f"choose {SAME_AS_LANGUAGE!r}", settings_path(), LANGUAGE_CLOCK)

    # Turns the switch beside the number on in a start with the default values, and then the switch for bringing back
    # the values, which has to be off still. That saves what the page shows.
    def turn_auto_restore_on(self, session: Session, steps: CaseContext) -> None:
        self.save_seed_lock(session, steps, True)
        require_switch(steps, "turn another switch", AUTO_RESTORE, False)
        saved = self.save_auto_restore(session, steps, True)
        self.assertEqual(FIRST_SEED, saved[VALUES_NAME][SEED_NAME])

    # An app that is killed has the changed settings of the randomizer and the chosen form of dates at the next start,
    # with the last good date format. Without the bringing back of the values, the start after that has the default
    # ones, and with it the last start has what the page showed. The user returns to the clock of the language at the
    # second start, and the third one still has it and logs no error. One test holds all of this, because each start
    # takes seconds.
    def test_the_next_starts_have_the_form_of_dates_and_the_settings_of_the_randomizer(self) -> None:
        self.start_without_settings()
        others = settings_path().read_bytes()

        with self.session() as session:
            steps = self.open_randomizer(session, FIRST_SEED, False)
            self.change_randomizer(session, steps, others)
            self.change_date_form(steps)
            self.kill_app(session)

        with self.session() as session:
            steps = self.open_randomizer(session, CHOSEN_SEED, True)
            self.save_auto_restore(session, steps, False)
            require_date_form(steps)
            self.return_to_the_clock_of_the_language(steps)

        with self.session() as session:
            steps = self.open_randomizer(session, FIRST_SEED, False)
            self.turn_auto_restore_on(session, steps)
            open_settings_page(steps)
            wait_for_dropdown(steps, CLICK_SETTINGS_BUTTON, CLOCK_LABEL, SAME_AS_LANGUAGE)

        with self.session() as session:
            self.open_randomizer(session, FIRST_SEED, True)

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
