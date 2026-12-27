# Live tests of the settings that the published desktop app keeps in a file. live_desktop.py runs them.
import sys
from pathlib import Path

from cases.damaged_settings import DAMAGED_FILE, DAMAGED_TEXT, DAMAGED_TITLE
from cases.language_cases import (LANGUAGE, choose_language, dropdown_and_button_show_the_same_language,
    open_language_list, require_language)
from desktop.desktop_test_case import DesktopTestCase
from desktop.kept_files import keep_game_files
from desktop.limits import START_SECONDS, WAIT_SECONDS
from driver.app_data import settings_path
from driver.phases import UI_SHOWN
from driver.session import Session
from driver.systems import LINUX

ENCODING = "utf-8"

# The code of the language that the tests choose.
LANGUAGE_CODE = '"de"'

# A text that holds no settings, and the name of the button that closes the message about it.
DAMAGED_SETTINGS = "{"
CLOSE_MESSAGE = "Close notification"

# The number of the messages of an app with damaged settings: the one about them and one about each game file.
MESSAGES = 3


# The settings.
class SettingsTests(DesktopTestCase):
    # The file in which the app keeps its settings, without any setting that the user changed. It holds the paths of the
    # two game files alone, with which the app opens the New Tab page. Removes it after the test too.
    def missing_settings(self) -> Path:
        settings = settings_path()
        self.remove_folder(settings.parent)
        keep_game_files()
        return settings

    # Chooses LANGUAGE in the list of the languages, and waits until the file holds it.
    def choose_language(self, session: Session, settings: Path) -> None:
        steps = self.shared_steps(session)
        open_language_list(steps)
        choose_language(steps)
        steps.wait(f"click {LANGUAGE!r}", f"{LANGUAGE_CODE} in {settings}",
            lambda: settings.read_text(ENCODING) if settings.exists() else "", lambda text: LANGUAGE_CODE in text)

    # A chosen language is there after the end of the app, also when the next start follows at once.
    def test_the_next_start_has_the_chosen_language(self) -> None:
        settings = self.missing_settings()

        with self.session() as session:
            self.choose_language(session, settings)

        with self.session() as session:
            require_language(self.shared_steps(session))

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
    # user changes a setting. The app then knows no game file either, so it opens Setup and has a message for each of
    # the two. WebKitGTK lists no text of a message, so on Linux only the number of their buttons tells of the third.
    def test_damaged_settings_show_a_message(self) -> None:
        settings = self.missing_settings()
        settings.write_text(DAMAGED_SETTINGS, ENCODING)
        texts = set() if sys.platform == LINUX else {DAMAGED_TITLE, DAMAGED_TEXT}

        with self.session() as session:
            session.waits.expect_error(DAMAGED_FILE)
            self.wait_for_output(session, "show the UI", UI_SHOWN, START_SECONDS)
            session.waits.wait_until("start with damaged settings", f"{MESSAGES} messages and the texts {texts}",
                lambda: [control.name for control in session.read_controls().walk()],
                lambda names: names.count(CLOSE_MESSAGE) == MESSAGES and texts.issubset(names), WAIT_SECONDS)
            session.waits.wait_for_expected_errors("start with damaged settings", START_SECONDS)
            self.assertEqual(DAMAGED_SETTINGS, settings.read_text(ENCODING))
