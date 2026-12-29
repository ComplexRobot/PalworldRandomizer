# Live tests of the lists of the areas and the characters of the loaded game in the published desktop app, on made-up
# files. live_desktop.py runs them.
from collections.abc import Callable

from cases.case_context import CaseContext
from cases.supplies import Supplies
from desktop.kept_files import FILE_NAMES, FOLDER
from desktop.limits import START_SECONDS
from desktop.member_steps import (AREA, AREA_GROUP, AREAS, CHARACTER, CHARACTER_GROUP, CHARACTERS, NIGHT_CHARACTER,
    filter_characters, open_members, require_icons, require_names, turn_member)
from desktop.randomizer_steps import open_randomizer_page
from desktop.randomizer_test_case import CHANGED_MEMBERS_NAME, RandomizerTestCase
from driver.screen_picture import take_picture
from driver.session import Session
from made_up_game_files import NIGHT_PAL, SPAWNER, groups_archive

# The names that the file of the app gives the two groups, and the members that the test turns off in each.
SAVED_AREAS = {"RandomizeField": [f"{SPAWNER}.uasset"]}
SAVED_CHARACTERS = {"SpawnPals": [NIGHT_PAL]}


# The lists on the page with the settings of the randomizer.
class MemberListTests(RandomizerTestCase):
    # Has the app start without any setting of the randomizer, with an archive that has a member for each group.
    def setUp(self) -> None:
        super().setUp()
        self.start_without_settings()
        (FOLDER / FILE_NAMES["Archive"]).write_bytes(groups_archive())

    # Opens the page in the started app.
    def open_page(self, session: Session) -> CaseContext:
        steps = self.shared_steps(session, Supplies(take_picture=take_picture))
        open_randomizer_page(steps)
        return steps

    # Makes the change, and requires the file to hold these members that are not as the switch of their group.
    def require_saved(self, session: Session, change: Callable[[], None], members: dict[str, list[str]]) -> None:
        self.assertEqual(members, self.save(session, change)[CHANGED_MEMBERS_NAME])

    # The lists show the areas and the characters of the game, these with their names in two languages and with icons.
    # An area and a character that the user turns off alone, this one in a filtered list, are off at the next start.
    def test_the_next_start_has_the_choice_of_each_member(self) -> None:
        with self.session() as session:
            steps = self.open_page(session)
            open_members(steps, session, AREAS, AREA_GROUP, AREA, True, START_SECONDS)
            self.require_saved(session, lambda: turn_member(steps, AREA, False), SAVED_AREAS)
            open_members(steps, session, CHARACTERS, CHARACTER_GROUP, CHARACTER, True, START_SECONDS)
            require_icons(steps)
            require_names(steps)
            filter_characters(steps)
            self.require_saved(session, lambda: turn_member(steps, NIGHT_CHARACTER, False),
                SAVED_AREAS | SAVED_CHARACTERS)

        with self.session() as session:
            steps = self.open_page(session)
            open_members(steps, session, AREAS, AREA_GROUP, AREA, False, START_SECONDS)
            open_members(steps, session, CHARACTERS, CHARACTER_GROUP, NIGHT_CHARACTER, False, START_SECONDS)
