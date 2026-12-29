# The groups of areas and of characters on the Randomizer Settings page as several files of the browser checks use them:
# the search box of a category, the button and the switch of each group, the tiles of the open lists, the words for the
# look of the page in the names of checks, and the way to load made-up game files and to open a category with them.
import json

from browser_files import ARCHIVE
from browser_game_data import check_status, drop_pair
from browser_page import NEXT_DRAWN, shown
from browser_randomizer_parts import CATEGORY, control_of, open_category, open_new_randomizer
from browsers.loaded_game_data import ready

# The search box of the category, and the button that empties it.
MEMBER_SEARCH = f"{CATEGORY}.querySelector('.search-box')"
CLEAR_BUTTON = f"{CATEGORY}.querySelector('.clear-button')"

# The groups that show, and the function that gives the label of the group.
GROUPS = f"[...{CATEGORY}.querySelectorAll('.member-group')]"
LABEL_OF = "(group => group.querySelector('.setting-label').lastChild.textContent)"

# The function that gives what the switch of a group or the tile of a member shows, as assistive technology tells it.
STATE_OF = """(control => control.indeterminate ? 'mixed'
    : control.checked || control.ariaChecked === 'true' ? 'on' : 'off')"""

# The tiles of the members of all open groups.
TILES = f"[...{CATEGORY}.querySelectorAll('.member-tile')]"

# The functions that give the title of a tile and tell whether it has the picture of an icon.
TITLE_OF = "(tile => tile.querySelector('.member-title').textContent)"
HAS_ICON_PICTURE = "(tile => tile.querySelector('.member-icon img')?.naturalWidth > 0)"

# What the page says when a search or a filter finds nothing.
NO_MATCH = f"{CATEGORY}.querySelector('.no-matches').textContent"

# The title of each member that shows, and the names of the open groups.
TITLES = f"{TILES}.map({TITLE_OF})"
OPEN_GROUPS = (f"{GROUPS}.filter(group => group.querySelector('.group-button')?.ariaExpanded === 'true')"
    f".map({LABEL_OF})")


# Has the browser lay out all tiles, also those that a look at the texts of the page would else find at the likely
# height of a tile, and ends this.
LAY_OUT_ALL = """(sheet => {
    sheet.replaceSync('.tile-grid > li { content-visibility: visible; }');
    document.adoptedStyleSheets.push(sheet);
})(new CSSStyleSheet())"""
LAY_OUT_NEAR = "document.adoptedStyleSheets.pop()"


# The group with the label.
def group_of(label):
    return f"{GROUPS}.find(group => {LABEL_OF}(group) === {json.dumps(label)})"


# The button that opens and closes the group with the label.
def group_button(label):
    return f"{group_of(label)}?.querySelector('.group-button')"


# What the switch of the group with the label shows.
def group_state(label):
    return f"{STATE_OF}({control_of(label)})"


# The tile of the member with the title.
def member_tile(title):
    return f"{TILES}.find(tile => {TITLE_OF}(tile) === {json.dumps(title)})"


# The words for the look of the page in a contrast theme or without one, for the names of checks and screenshots.
def theme_words(has_theme):
    return "in a contrast theme" if has_theme else "in the usual look"


# Scrolls the element among the lists into the window, and returns its expression. The browser then lays out the tiles
# that came near, whose heights can move the element, so this scrolls once more.
def reached(page, element):
    shown(page, element)
    page.value(NEXT_DRAWN)
    return shown(page, element)


# Presses the button of the group with the label, which is then open or closed as told.
def press_group(page, label, press, is_open=True):
    press(reached(page, group_button(label)))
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
    open_new_randomizer(page)
    open_category(page, title, page.click_element)
    page.wait_for(f"{MEMBER_SEARCH} !== null", True)
