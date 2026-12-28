import json
from collections.abc import Callable
from pathlib import Path

from cases.case_context import CaseContext
from cases.randomizer_cases import ADDITIONAL_SETTINGS, AUTO_RESTORE
from desktop.desktop_test_case import DesktopTestCase
from desktop.kept_files import ENCODING, VERSION_NAME, keep_game_files
from desktop.randomizer_files import DRAFT_ENDING, config_path, file_state
from desktop.randomizer_steps import (SEED, SEED_LOCK, enter_number, open_category, open_randomizer_page,
    require_number, require_switch, turn_switch)
from desktop.replaced_file import read_replaced_file
from driver.app_data import RANDOMIZER_FILE, settings_path
from driver.session import Session
from made_up_game_files import GAME_VERSION

# The names that the files give the number and the switch that the tests change.
SEED_NAME = "RandomSeed"
SEED_LOCK_NAME = "RandomSeedLocked"

# The names that the file of the app gives the part with the values of the settings, and the switch that chooses whether
# a start brings them back.
VALUES_NAME = "Values"
AUTO_RESTORE_NAME = "AutoRestore"

# The name that the file gives the areas and characters that the user turned on or off alone.
CHANGED_MEMBERS_NAME = "ChangedMembers"

# The number at a first start and the one that the tests type.
FIRST_SEED = 0
CHOSEN_SEED = 7654321

# The seconds after the page showed a change in which the file has to hold it.
SAVED_SECONDS = 2


# A test that changes the settings of the randomizer on their page and reads the file in which the app keeps them.
class RandomizerTestCase(DesktopTestCase):
    # The file in which the app keeps the settings of the randomizer.
    @property
    def randomizer_file(self) -> Path:
        return config_path(RANDOMIZER_FILE)

    # Has the app start without any setting that the user changed, and removes its settings after the test too. The file
    # with the other settings holds the game files and the version of the game, which the app would else add to it once
    # it loaded the game data.
    def start_without_settings(self) -> None:
        settings = settings_path()
        self.remove_folder(settings.parent)
        keep_game_files()
        kept = json.loads(settings.read_text(ENCODING))
        settings.write_text(json.dumps({**kept, VERSION_NAME: GAME_VERSION}), ENCODING)

    # Opens the page in the started app and then its category ADDITIONAL_SETTINGS, and requires that this shows the
    # number and the switch.
    def open_randomizer(self, session: Session, seed: int, is_locked: bool) -> CaseContext:
        steps = self.shared_steps(session)
        step = f"open {ADDITIONAL_SETTINGS!r}"
        open_randomizer_page(steps)
        open_category(steps, ADDITIONAL_SETTINGS)
        require_number(steps, step, SEED, seed)
        require_switch(steps, step, SEED_LOCK, is_locked)
        return steps

    # Makes the change on the page, waits until the app replaced its file, and returns what the file holds then. No
    # draft of the file stays.
    def save(self, session: Session, change: Callable[[], None]) -> dict[str, object]:
        path = self.randomizer_file
        before = file_state(path)
        change()
        session.waits.wait_until("change a setting", f"a new file {path}", lambda: file_state(path),
            lambda state: state not in (None, before), SAVED_SECONDS)
        self.assertFalse(path.with_name(path.name + DRAFT_ENDING).exists())
        return json.loads(session.waits.wait_until("change a setting", f"the text of {path}",
            lambda: read_replaced_file(path), bool, SAVED_SECONDS))

    # Turns the switch beside the number, and requires that the file holds this.
    def save_seed_lock(self, session: Session, steps: CaseContext, is_on: bool) -> dict[str, object]:
        saved = self.save(session, lambda: turn_switch(steps, SEED_LOCK, is_on))
        self.assertEqual(is_on, saved[VALUES_NAME][SEED_LOCK_NAME])
        return saved

    # Types the number, and requires that the file holds it.
    def save_seed(self, session: Session, steps: CaseContext, seed: int) -> dict[str, object]:
        saved = self.save(session, lambda: enter_number(steps, SEED, seed))
        self.assertEqual(seed, saved[VALUES_NAME][SEED_NAME])
        return saved

    # Turns the switch for bringing back the values, and requires that the file holds this.
    def save_auto_restore(self, session: Session, steps: CaseContext, is_on: bool) -> dict[str, object]:
        saved = self.save(session, lambda: turn_switch(steps, AUTO_RESTORE, is_on))
        self.assertEqual(is_on, saved[AUTO_RESTORE_NAME])
        return saved
