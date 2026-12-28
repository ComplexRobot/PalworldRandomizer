# The groups of areas and of characters on the Randomizer Settings page as several files of the browser checks use them:
# the search box of a category, the button and the switch of each group, the rows of the open lists, and the way to load
# made-up game files and to open a category with them.
import json

from browser_app import PLUS
from browser_files import ARCHIVE
from browser_game_data import check_status, drop_pair
from browser_page import shown
from browser_randomizer_parts import CATEGORY, control_of, open_category, open_randomizer
from browsers.loaded_game_data import ready

# The search box of the category, and the button that empties it.
MEMBER_SEARCH = f"{CATEGORY}.querySelector('.search-box')"
CLEAR_BUTTON = f"{CATEGORY}.querySelector('.clear-button')"

# The groups that show, and the function that gives the label of the group.
GROUPS = f"[...{CATEGORY}.querySelectorAll('.member-group')]"
LABEL_OF = "(group => group.querySelector('.setting-label').lastChild.textContent)"

# The function that gives what the switch shows, as assistive technology tells it.
STATE_OF = "(control => control.indeterminate ? 'mixed' : control.checked ? 'on' : 'off')"

# The rows of the members of all open groups, the function that gives the switch of the row, and the switches.
ROWS = f"[...{CATEGORY}.querySelectorAll('.member-row')]"
SWITCH_OF = "(row => row.querySelector('.switch'))"
MEMBER_SWITCHES = f"{ROWS}.map({SWITCH_OF})"

# The title of each member that shows, and the names of the open groups.
TITLES = f"{ROWS}.map(row => row.querySelector('.member-title').textContent)"
OPEN_GROUPS = (f"{GROUPS}.filter(group => group.querySelector('.group-button')?.ariaExpanded === 'true')"
    f".map({LABEL_OF})")


# The group with the label.
def group_of(label):
    return f"{GROUPS}.find(group => {LABEL_OF}(group) === {json.dumps(label)})"


# The button that opens and closes the group with the label.
def group_button(label):
    return f"{group_of(label)}?.querySelector('.group-button')"


# What the switch of the group with the label shows.
def group_state(label):
    return f"{STATE_OF}({control_of(label)})"


# The switch of the member with the title.
def member_switch(title):
    return f"{SWITCH_OF}({ROWS}.find(row => row.querySelector('.member-title').textContent === {json.dumps(title)}))"


# Presses the button of the group with the label, which is then open or closed as told.
def open_group(page, label, press, is_open=True):
    press(shown(page, group_button(label)))
    page.wait_for(f"{group_button(label)}.ariaExpanded", json.dumps(is_open))


# Puts the text into the search box by the keyboard.
def search_members(page, text):
    page.value(f"{MEMBER_SEARCH}.select()")
    page.type_text(text)
    page.wait_for(f"{MEMBER_SEARCH}.value", text)


# Loads the archive with the made-up mapping file of the folder on Setup, which shows, and opens the category with the
# title in a new tab.
def load_game(page, results, folder, archive, title):
    (folder / ARCHIVE).write_bytes(archive)
    drop_pair(page, folder)
    check_status(page, results, f"Setup before the lists of {title}", ready())
    page.click_element(PLUS)
    open_randomizer(page, page.click_element)
    open_category(page, title, page.click_element)
    page.wait_for(f"{MEMBER_SEARCH} !== null", True)
