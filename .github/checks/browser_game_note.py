# The checks of the note over the groups of areas and characters in a real browser, for browser_subpath.py: it leads to
# Setup without the game files and after a refusal, and says that the app is loading them meanwhile. The page ran
# RECORD_TOLD and HOLD_ICONS, so that the loading waits until the checks end it.
from browser_app import IS_VISIBLE, PLUS, TOLERANCE
from browser_files import ARCHIVE, MAPPINGS, drop_on
from browser_game_data import (BROKEN_MAPPINGS, IS_HELD, RELEASE, check_status, drop_pair, made_up_folder,
    start_without_files)
from browser_member_parts import GROUPS, MEMBER_SEARCH, group_state
from browser_menu import tab_at
from browser_page import shown
from browser_pages import SCROLLER
from browser_randomizer_parts import AREAS, CATEGORY, SPAWNS, control_of, open_category, open_randomizer
from desktop.setup_texts import LOADING, WORKS
from made_up_game_files import DAMAGED_MAPPINGS_FILE

# The places of the tabs with Setup and with the page of the randomizer.
SETUP_PLACE = 0
RANDOMIZER_PLACE = 1

# The text of the note, whether a screen reader tells its changes, and how many buttons it has.
NOTE = f"{CATEGORY}.querySelector('.game-note')"
NOTE_TEXT = f"{NOTE}.querySelector('[role=status]')?.textContent"
NOTE_STATE = f"[{NOTE_TEXT}, {NOTE}.querySelectorAll('button').length]"
NEEDED = {AREAS: "The app needs the game files to show the single areas of each group.",
    SPAWNS: "The app needs the game files to show the single characters of each group."}
LOADING_NOTE = "The app is loading the game files. The lists of the groups show once it is done."

# Keeps each text that the note gets from now on.
TEXTS = "globalThis.browserCheckNotes"
WATCH_NOTE = f"""{TEXTS} = [];
new MutationObserver(() => {{ {TEXTS}.push({NOTE_TEXT}); }})
    .observe({NOTE}, {{ subtree: true, childList: true, characterData: true }});"""

# The seconds in which the note must not change during the loading.
QUIET_SECONDS = 3

# The top of the switch of each group.
TOPS = f"{GROUPS}.map(group => group.querySelector('.switch').getBoundingClientRect().top)"

# A group whose switch the checks turn during the loading.
GROUP = "Police"


# Checks that the note leads to Setup in both categories. The state names what the app did before.
def check_needed(page, results, state):
    for title in (SPAWNS, AREAS):
        open_category(page, title, page.click_element)
        results.check_value(page, f"Note of {title} {state}", NOTE_STATE, [NEEDED[title], 1])
        results.check_value(page, f"Button in the note of {title} {state}",
            f"{IS_VISIBLE}({NOTE}.querySelector('button'))", True)


# Checks the note of both categories during the loading, that it stays as it is, and that the switch of a group works.
def check_loading(page, results):
    for title in (AREAS, SPAWNS):
        open_category(page, title, page.click_element)
        results.check_value(page, f"Note of {title} during the loading", NOTE_STATE, [LOADING_NOTE, 0])

    page.value(WATCH_NOTE)

    for state in ("off", "on"):
        page.click_element(shown(page, control_of(GROUP)))
        results.check_value(page, f"Group turned {state} during the loading", group_state(GROUP), state)

    changed = page.waits_for(f"{TEXTS}.length > 0", True, QUIET_SECONDS)
    results.check("Note without a change during the loading", not changed, f"the note got {page.value(TEXTS)}")
    page.save_screenshot("Game-note-during-the-loading")


# Checks that the lists take the place of the note, and that each switch of a group stays where it was. At its top, the
# browser does not scroll the page to hide a move.
def check_arrival(page, results):
    page.value(f"{SCROLLER}.scrollTop = 0")
    before = page.value(TOPS)
    page.value(RELEASE)
    page.wait_for(f"{MEMBER_SEARCH} !== null", True)
    after = page.value(TOPS)
    moves = [round(new - old, 1) for old, new in zip(before, after, strict=True)]
    results.check("Groups at their places after the loading", all(abs(move) < TOLERANCE for move in moves),
        f"the switches moved by {moves}")
    results.check_value(page, "No note after the loading", f"{NOTE} === null", True)


# Runs the checks of this file on the page of a first visit.
def check_game_note(page, results):
    start_without_files(page)
    page.click_element(PLUS)
    open_randomizer(page, page.click_element)
    check_needed(page, results, "without the game files")

    with made_up_folder() as folder:
        page.click_element(tab_at(SETUP_PLACE))
        drop_pair(page, folder)
        check_status(page, results, "Setup before the note during the loading", LOADING)
        page.wait_for(IS_HELD, True)
        page.click_element(tab_at(RANDOMIZER_PLACE))
        check_loading(page, results)
        check_arrival(page, results)
        page.click_element(tab_at(SETUP_PLACE))
        drop_on(page, MAPPINGS, folder / DAMAGED_MAPPINGS_FILE)
        check_status(page, results, "Setup before the note after a refusal",
            f"{WORKS.format(ARCHIVE)}\n{BROKEN_MAPPINGS}")

    page.click_element(tab_at(RANDOMIZER_PLACE))
    check_needed(page, results, "after a refusal")
