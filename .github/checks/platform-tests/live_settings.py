# Live tests of the settings that the published desktop app keeps in a file. live_desktop.py runs them.
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from desktop.desktop_test_case import DesktopTestCase
from desktop.limits import START_SECONDS, WAIT_SECONDS
from driver.app_data import app_data_folder
from driver.control import Control
from driver.phases import UI_SHOWN
from driver.role import Role
from driver.session import Session
from driver.synchronizer import wait_until
from driver.systems import LINUX

ENCODING = "utf-8"

# The name of the button that opens the list of the languages, a language in it and its code.
LANGUAGE_BUTTON = "Language"
LANGUAGE = "Deutsch"
LANGUAGE_CODE = '"de"'

# A text that holds no settings, what the app says about it, and the name of the button that closes the message.
DAMAGED_SETTINGS = "{"
DAMAGED_TITLE = "Settings could not be read"
DAMAGED_FILE = "Setup.json could not be read."
DAMAGED_TEXT = f"{DAMAGED_FILE} Its settings start with their default values."
CLOSE_MESSAGE = "Close notification"


# The settings.
class SettingsTests(DesktopTestCase):
    # The file in which the app keeps its settings, and which is missing as before a first start. Removes it after the
    # test too.
    def missing_settings(self) -> Path:
        folder = app_data_folder() / "Config"
        shutil.rmtree(folder, ignore_errors=True)
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        return folder / "Setup.json"

    # Opens the list of the languages, and waits until it holds a control that accept takes. Returns that control.
    def open_languages(self, session: Session, expected: str, accept: Callable[[Control], bool]) -> Control:
        button = self.wait_for_control(session, "look for the languages", f"a button {LANGUAGE_BUTTON!r}",
            lambda control: control.role is Role.BUTTON and control.name == LANGUAGE_BUTTON)
        session.actions.click(button.bounds.center)
        return self.wait_for_control(session, "click the button of the languages", expected, accept)

    # Chooses LANGUAGE, and waits until the file holds it.
    def choose_language(self, session: Session, settings: Path) -> None:
        row = self.open_languages(session, f"a row {LANGUAGE!r}", lambda control: control.name == LANGUAGE)
        session.actions.click(row.bounds.center)
        session.waits.wait_until(f"click {LANGUAGE!r}", f"{LANGUAGE_CODE} in {settings}",
            lambda: settings.read_text(ENCODING) if settings.exists() else "", lambda text: LANGUAGE_CODE in text,
            WAIT_SECONDS)

    # Requires the check mark in the list of the languages at LANGUAGE.
    def check_language(self, session: Session) -> None:
        self.open_languages(session, f"a check mark at {LANGUAGE!r}",
            lambda control: control.selected and LANGUAGE in [held.name for held in control.walk()])

    # A chosen language is there after the end of the app, also when the next start follows at once.
    def test_the_next_start_has_the_chosen_language(self) -> None:
        settings = self.missing_settings()

        with self.session() as session:
            self.wait_for_ui(session)
            self.choose_language(session, settings)

        with self.session() as session:
            self.wait_for_ui(session)
            self.check_language(session)

    # An app that starts beside a running one has the language that the user chose there. The running one ends before
    # the test looks at the other, so that no window covers it.
    def test_an_app_beside_another_one_has_the_same_language(self) -> None:
        settings = self.missing_settings()

        with self.session() as session:
            self.wait_for_ui(session)
            self.choose_language(session, settings)
            self.target = self.new_target()
            beside = self.enterContext(self.session())
            self.wait_for_ui(beside)

        self.check_language(beside)

    # An app with a damaged file of settings starts, tells the user and logs the error. It keeps the file until the
    # user changes a setting. WebKitGTK lists no text of the message, so on Linux only its button tells of it.
    def test_damaged_settings_show_a_message(self) -> None:
        settings = self.missing_settings()
        settings.parent.mkdir(parents=True)
        settings.write_text(DAMAGED_SETTINGS, ENCODING)
        app = self.target.app
        self.addCleanup(app.stop)
        app.start()
        expected = {CLOSE_MESSAGE, *([] if sys.platform == LINUX else [DAMAGED_TITLE, DAMAGED_TEXT])}
        wait_until(self.clock, "start with damaged settings", f"the line {UI_SHOWN!r} in the app's output", self.output,
            lambda output: UI_SHOWN in output, START_SECONDS)
        wait_until(self.clock, "look for the message", f"the controls {expected}",
            lambda: {control.name for control in self.target.control_reader.read_controls().walk()}, expected.issubset,
            WAIT_SECONDS)
        wait_until(self.clock, "look into the error log", f"one entry with {DAMAGED_FILE!r}", app.new_errors,
            lambda errors: len(errors) == 1 and DAMAGED_FILE in errors[0], START_SECONDS)
        self.assertEqual(DAMAGED_SETTINGS, settings.read_text(ENCODING))
