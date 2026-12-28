# The rows and controls of the Randomizer Settings page as several files of the browser checks read and use them: the
# controls of the category that shows, by their names, with their values and which of them are disabled, and the way to
# open a category, to press a control and to choose in a dropdown.
import json

from browser_app import IS_VISIBLE, SHOWN_PAGE, page_button
from browser_category_parts import CATEGORIES, RANDOMIZER_CATEGORIES, categories_with, category_button
from browser_key_presses import repeat_until
from browser_page import shown
from browser_panel_parts import strip_of
from browser_settings_panels import RANDOMIZER_PAGE
from browsers.settings_key import SETTINGS_FOLDER
from cases.border_cases import PANEL

# The titles of the categories, one by one.
(RANDOMIZE, AREA_GROUPS, SPAWN_GROUPS, PROBABILITY, SPAWNS, LEVELS, COUNTS,
    ADDITIONAL) = RANDOMIZER_CATEGORIES

# How many controls each category has. The weights of the rarities are 11 of those under Probability, and the switch
# Auto-Restore Settings is one of the additional ones.
CONTROL_COUNTS = {RANDOMIZE: 10, AREA_GROUPS: 11, SPAWN_GROUPS: 27, PROBABILITY: 25, SPAWNS: 18, LEVELS: 13,
    COUNTS: 15, ADDITIONAL: 8}

# The names of controls that the checks use, and the choices of the dropdown at first and with random levels.
NO_RANDOMIZATION = "No Randomization"
ALL_SPECIES = "All Species Everywhere"
SCALE_MODE = "Scale Mode"
FULL_SCALE = "Full"
RANDOM_SCALE = "Random"

# The part of the page with the category, and the list of its controls in the order of the document.
CATEGORY = f"{SHOWN_PAGE}.querySelector('.randomizer-category')"
CONTROLS = f"[...{CATEGORY}.querySelectorAll('input, select')]"

# The function that gives the name of the control without the unit after it.
NAME_OF = "(control => control.ariaLabel?.replace(/ \\(%\\)$/, '') ?? null)"

# The function that gives the value of the control: whether a switch or an option is on, or the text of any other one.
VALUE_OF = "(control => ['checkbox', 'radio'].includes(control.type) ? control.checked : control.value)"

# The value of each control by its name, and the names of the disabled ones.
VALUES = f"Object.fromEntries({CONTROLS}.map(control => [{NAME_OF}(control), {VALUE_OF}(control)]))"
DISABLED = f"{CONTROLS}.filter(control => control.disabled).map({NAME_OF})"

# The text in which the browser keeps the settings of the randomizer, or null before the first change.
SAVED = f"localStorage.getItem({json.dumps(f'{SETTINGS_FOLDER}RandomizerSettings.json')})"


# The control with the name on the page of the selected tab.
def control_of(name):
    return f"{CONTROLS}.find(control => {NAME_OF}(control) === {json.dumps(name)})"


# The value of the control with the name.
def value_of(name):
    return f"{VALUE_OF}({control_of(name)})"


# The saved value of the setting with the internal name, or null while none is saved.
def saved_value(name):
    return f"JSON.parse({SAVED})?.Values[{json.dumps(name)}] ?? null"


# Opens the Randomizer Settings page from the New Tab page, with the way to press a button.
def open_randomizer(page, press):
    press(page_button(RANDOMIZER_PAGE))
    page.wait_for(CATEGORIES, categories_with(RANDOMIZE))


# Opens the category with the title by the list, with the way to press a button. The list first opens from its strip
# when the page is too small for it.
def open_category(page, title, press):
    button = category_button(title)

    if page.value(f"{IS_VISIBLE}({strip_of(PANEL)})"):
        press(shown(page, strip_of(PANEL)))
        page.wait_for(f"{IS_VISIBLE}({button})", True)

    press(shown(page, button))
    page.wait_for(CATEGORIES, categories_with(title))


# Clicks the switch or the option with the name, which is then on or off as told.
def click_control(page, name, is_on):
    page.click_element(shown(page, control_of(name)))
    page.wait_for(value_of(name), is_on)


# Goes through the choices of the dropdown with the name by the key until it has the choice.
def choose(page, name, choice, key):
    page.value(f"{control_of(name)}.focus()")
    repeat_until(page, f"{value_of(name)} === {json.dumps(choice)}", lambda: page.press_key(key))


# Turns the randomization off and lets the levels be random, which disables most settings.
def disable_most(page):
    open_category(page, AREA_GROUPS, page.click_element)
    click_control(page, NO_RANDOMIZATION, True)
    open_category(page, LEVELS, page.click_element)
    choose(page, SCALE_MODE, RANDOM_SCALE, "ArrowDown")
