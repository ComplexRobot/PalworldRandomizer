# Live tests of the page with the settings of the randomizer in the published desktop app on Windows: the file in which
# version 2.x kept them, and a change that the disk refuses. live_desktop.py runs them on Windows alone.
# live_settings.py tests on every system what the next start shows.
import json

from cases.case_context import CaseContext
from cases.damaged_settings import DAMAGED_SETTINGS, DAMAGED_TITLE, RANDOMIZER_DEFAULTS
from desktop.kept_files import ENCODING
from desktop.randomizer_files import RELEASED_FILE, config_path, file_state, released_content, setting_names
from desktop.randomizer_steps import SEED, enter_number, require_number
from desktop.randomizer_test_case import (AUTO_RESTORE_NAME, CHANGED_MEMBERS_NAME, CHOSEN_SEED, FIRST_SEED,
    SEED_LOCK_NAME, SEED_NAME, VALUES_NAME, RandomizerTestCase)
from driver.app_data import CLOSE_MESSAGE, RANDOMIZER_FILE
from driver.session import Session

# The one setting that no file of version 2.x holds. It is off at first.
NEW_NAME = "SpawnAdditionalSymbols"

# The text of the message about a file of version 2.x that the app could not read, and the title and the text of the one
# about a change that it could not save.
DAMAGED_RELEASED_TEXT = f"{RELEASED_FILE} of version 2.x could not be read. {RANDOMIZER_DEFAULTS}"
UNSAVED_TITLE = "Settings could not be saved"
UNSAVED_TEXT = f"{RANDOMIZER_FILE} could not be saved. The page shows your values until the next start."


# The settings of the randomizer on Windows, the one system on which a version 2.x wrote a file with them.
class RandomizerSettingsTests(RandomizerTestCase):
    # Has the app start without any setting of its own.
    def setUp(self) -> None:
        super().setUp()
        self.start_without_settings()

    # Requires that the step left the app with one message, which has the title and the text, and that no second one
    # comes.
    def require_message(self, session: Session, steps: CaseContext, step: str, title: str, text: str) -> None:
        self.wait_for_messages(session, step, (title,), text)
        steps.hold(step, "one message", lambda: len(steps.locators().named(CLOSE_MESSAGE)), lambda count: count == 1)

    # Until the first change, the page shows the values of the file of version 2.x, and the app writes no file of its
    # own. The change saves the values of all settings. From then on, the file of version 2.x no longer counts, also
    # when version 2.x changes it. The app itself never changes it.
    def test_the_file_of_version_2_counts_until_the_first_change(self) -> None:
        released = config_path(RELEASED_FILE)
        content = released_content()
        released.write_bytes(content)
        state = file_state(released)
        values = json.loads(content)

        with self.session() as session:
            steps = self.open_randomizer(session, values[SEED_NAME], True)
            self.assertFalse(self.randomizer_file.exists())
            saved = self.save_seed_lock(session, steps, False)
            expected = {name: values.get(name) for name in setting_names()} | {SEED_LOCK_NAME: False, NEW_NAME: False}
            self.assertEqual({AUTO_RESTORE_NAME: True, VALUES_NAME: expected, CHANGED_MEMBERS_NAME: {}}, saved)

        self.assertEqual((content, state), (released.read_bytes(), file_state(released)))
        released.write_text(json.dumps({**values, SEED_NAME: CHOSEN_SEED}), ENCODING)

        with self.session() as session:
            self.open_randomizer(session, values[SEED_NAME], False)

    # A damaged file of version 2.x gets a message and an entry in the error log. The page shows the default values, and
    # the file stays as it is.
    def test_a_damaged_file_of_version_2_shows_a_message(self) -> None:
        released = config_path(RELEASED_FILE)
        released.write_text(DAMAGED_SETTINGS, ENCODING)

        with self.session() as session:
            session.waits.expect_error(RELEASED_FILE)
            steps = self.open_randomizer(session, FIRST_SEED, False)
            self.require_message(session, steps, "start with a damaged file of version 2.x", DAMAGED_TITLE,
                DAMAGED_RELEASED_TEXT)

        self.assertEqual(DAMAGED_SETTINGS, released.read_text(ENCODING))

    # A change that the disk refuses, here because a folder stands in the place of the file, gets a message and an entry
    # in the error log, and the page keeps it. The next change that the app can save takes the message away and saves
    # both. The app saves alike on every system.
    def test_a_refused_save_shows_a_message_until_the_next_one(self) -> None:
        path = self.randomizer_file
        aside = path.with_suffix(".aside")

        with self.session() as session:
            steps = self.open_randomizer(session, FIRST_SEED, False)
            self.save_seed_lock(session, steps, True)
            session.waits.expect_error(RANDOMIZER_FILE)
            path.rename(aside)
            path.mkdir()
            enter_number(steps, SEED, CHOSEN_SEED)
            self.require_message(session, steps, f"type {CHOSEN_SEED} without a file to save it in",
                UNSAVED_TITLE, UNSAVED_TEXT)
            require_number(steps, "show the message", SEED, CHOSEN_SEED)
            path.rmdir()
            aside.rename(path)
            saved = self.save_seed_lock(session, steps, False)
            self.assertEqual(CHOSEN_SEED, saved[VALUES_NAME][SEED_NAME])
            steps.wait("save the next change", "no message", lambda: steps.locators().named(CLOSE_MESSAGE),
                lambda found: not found)
