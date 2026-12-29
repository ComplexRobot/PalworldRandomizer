import tempfile
from pathlib import Path

from browsers.game_data_checks import ARCHIVE, GameDataChecks
from browsers.start_limits import LOAD_SECONDS, STEP_SECONDS
from browsers.written_files import write_files
from cases.case_context import CaseContext
from cases.messages import close_messages
from cases.settings_page import open_settings_page
from cases.supplies import Supplies
from cases.target_profile import TargetProfile
from desktop.member_steps import (AREA, AREA_GROUP, AREAS, CHARACTER, CHARACTER_GROUP, CHARACTERS, NIGHT_CHARACTER,
    filter_characters, open_members, require_icons, require_names, turn_member)
from desktop.randomizer_steps import open_randomizer_page
from driver.session import Session
from made_up_game_files import groups_archive


# The check of the lists of the areas and the characters of the loaded game in one real browser.
class MemberListChecks(GameDataChecks):
    # Requires the lists to show the areas and the characters of the chosen files, these with their names in two
    # languages and with icons, and an area and a character that the user turns off alone, this one in a filtered list,
    # to be off after a reload, once the user chose the files again. The steps use the supplies on the target of the
    # profile. Returns whether the check passed.
    def check_lists(self, profile: TargetProfile, supplies: Supplies) -> bool:
        # Loads the game, changes a member of each list, and does the same after a reload without the changes.
        def steps(session: Session) -> str:
            context = CaseContext(session, profile, supplies)

            with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
                files = write_files(folder)
                files[ARCHIVE].write_bytes(groups_archive())
                self._choose_files(session, files.values())
                self._open_page(session, context)
                open_members(context, session, AREAS, AREA_GROUP, AREA, True, LOAD_SECONDS)
                turn_member(context, AREA, False)
                open_members(context, session, CHARACTERS, CHARACTER_GROUP, CHARACTER, True, LOAD_SECONDS)
                require_icons(context)
                require_names(context)
                filter_characters(context)
                turn_member(context, NIGHT_CHARACTER, False)
                context.reload()
                open_settings_page(context)
                self._choose_files(session, files.values())
                self._open_page(session, context)
                open_members(context, session, AREAS, AREA_GROUP, AREA, False, LOAD_SECONDS)
                open_members(context, session, CHARACTERS, CHARACTER_GROUP, NIGHT_CHARACTER, False, LOAD_SECONDS)

            return f"{AREA} and {NIGHT_CHARACTER}, both off after a reload"

        return self._passes("the lists show the game and keep the choices", steps)

    # Opens the page with the settings of the randomizer in a new tab, once no message covers it.
    def _open_page(self, session: Session, context: CaseContext) -> None:
        close_messages(session, STEP_SECONDS)
        context.add_tab()
        open_randomizer_page(context)
