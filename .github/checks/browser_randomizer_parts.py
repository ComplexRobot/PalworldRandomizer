# The rows and controls of the Randomizer Settings page as several files of the browser checks read and use them: the
# controls of the category that shows, by their names, with their values and which of them are disabled, a range of two
# numbers, how far a drag changes a number, a long description, its button and its last part, and the way to open a
# category, to press a control or a description, to find the place of a number and to choose in a dropdown.
import json
import time
from types import MappingProxyType

from browser_app import IS_VISIBLE, NOT_IN_HIDDEN, PLUS, SETTLE_SECONDS, SHOWN_PAGE, page_button
from browser_category_parts import CATEGORIES, RANDOMIZER_CATEGORIES, categories_with, category_button
from browser_key_presses import repeat_until
from browser_page import shown
from browser_panel_parts import strip_of
from cases.border_cases import PANEL
from cases.new_tab_page import RANDOMIZER_PAGE
from cases.randomizer_cases import CHOSEN_SCALE_MODE, LESS, MORE, SCALE_MODE
from driver.app_data import RANDOMIZER_FILE, SETTINGS_FOLDER
from driver.role import Role

# The titles of the categories, one by one.
(AREAS, AREA_GROUPS, SPAWN_GROUPS, PROBABILITY, SPAWNS, LEVELS, COUNTS,
    ADDITIONAL) = RANDOMIZER_CATEGORIES

# How many controls each category has. The weights of the rarities are 11 of those under Probability, and the switch
# Auto-Restore Settings is one of the additional ones.
CONTROL_COUNTS = MappingProxyType({AREAS: 8, AREA_GROUPS: 11, SPAWN_GROUPS: 27, PROBABILITY: 25, SPAWNS: 19,
    LEVELS: 13, COUNTS: 15, ADDITIONAL: 10})

# Two options of one group.
NO_RANDOMIZATION = "No Randomization"
ALL_SPECIES = "All Species Everywhere"

# The name of the row with the weights of the rarities, and those of its number boxes in the order of the rarities.
WEIGHT_ROW = "Weight Of Each Rarity"
WEIGHTS = tuple(f"{WEIGHT_ROW}: Rarity {rarity}" for rarity in (*range(1, 11), 20))

# The two ends of a range.
GROUP_MINIMUM = "Randomized Group Size: Minimum"
GROUP_MAXIMUM = "Randomized Group Size: Maximum"

# How far a drag goes sideways, in CSS pixels, and by how much it changes a number.
DRAG = 40
DRAG_STEPS = 8

# The roles of a number box, of a switch and of the switch of a group, which can be mixed.
NUMBER_ROLE = Role.NUMBER_BOX.value
SWITCH_ROLE = Role.SWITCH.value
GROUP_ROLE = "checkbox"

# The selector of the part of the page with the category that shows, that part, and the list of the controls of its
# settings in the order of the document, which leaves out the tools over the groups.
CATEGORY_SELECTOR = f".randomizer-category{NOT_IN_HIDDEN}"
CATEGORY = f"{SHOWN_PAGE}.querySelector('{CATEGORY_SELECTOR}')"
CONTROLS = f"[...{CATEGORY}.querySelectorAll(':is(input, select):not(.member-tools *)')]"

# The selectors of a long description, of the paragraphs and items in an open one, of its button and of the symbol in
# this, which only shows while the description is cut, and all these buttons of the category.
LONG_DESCRIPTION = ".long-description"
DESCRIPTION_PARTS = "p, li"
BUTTON_SELECTOR = ".description-button"
SYMBOL_SELECTOR = ".open-symbol"
BUTTONS = f"[...{CATEGORY}.querySelectorAll('{BUTTON_SELECTOR}')]"

# The function that gives the last paragraph or item of the open description around the button.
LAST_PART_OF = (f"(button => [...button.closest('{LONG_DESCRIPTION}').querySelectorAll('{DESCRIPTION_PARTS}')]"
    ".at(-1))")

# How many long descriptions each category has at a first start, which are 19 together.
LONG_COUNTS = MappingProxyType({AREAS: 0, AREA_GROUPS: 2, SPAWN_GROUPS: 2, PROBABILITY: 5, SPAWNS: 2, LEVELS: 8,
    COUNTS: 0, ADDITIONAL: 0})

# The unit at the end of the names of some controls, and the function that gives the name of the control without it.
PERCENT_UNIT = " (%)"
NAME_OF = f"(control => control.ariaLabel?.replace('{PERCENT_UNIT}', '') ?? null)"

# The function that tells whether the control is a switch or an option, and the one that gives the value of the control:
# whether a switch or an option is on, or the text of any other one.
IS_SWITCH_OR_OPTION = "(control => ['checkbox', 'radio'].includes(control.type))"
VALUE_OF = f"(control => {IS_SWITCH_OR_OPTION}(control) ? control.checked : control.value)"

# The value of each control by its name, and the names of the disabled ones.
VALUES = f"Object.fromEntries({CONTROLS}.map(control => [{NAME_OF}(control), {VALUE_OF}(control)]))"
DISABLED = f"{CONTROLS}.filter(control => control.disabled).map({NAME_OF})"

# The text in which the browser keeps the settings of the randomizer, or null before the first change.
SAVED = f"localStorage.getItem({json.dumps(f'{SETTINGS_FOLDER}{RANDOMIZER_FILE}')})"


# The control with the name on the page of the selected tab.
def control_of(name):
    return f"{CONTROLS}.find(control => {NAME_OF}(control) === {json.dumps(name)})"


# The button in the description of the row with the name, whether it shows more or less.
def button_of(name):
    names = json.dumps([f"{words} {name}" for words in (MORE, LESS)])
    return f"{BUTTONS}.find(button => {names}.includes(button.ariaLabel))"


# The long description of the row with the name, with its button in it.
def description_of(name):
    return f"{button_of(name)}.closest('{LONG_DESCRIPTION}')"


# The last paragraph or item of the open description of the row with the name. Its middle can be in reach in a window
# that is too low for that of the whole description.
def last_part_of(name):
    return f"{LAST_PART_OF}({button_of(name)})"


# The value of the control with the name.
def value_of(name):
    return f"{VALUE_OF}({control_of(name)})"


# The saved value of the setting with the internal name, or null while none is saved.
def saved_value(name):
    return f"JSON.parse({SAVED})?.Values[{json.dumps(name)}] ?? null"


# What the boxes of the two ends of the range show and what the browser keeps of them.
GROUP_RANGE = (f"[{value_of(GROUP_MINIMUM)}, {value_of(GROUP_MAXIMUM)}, {saved_value('GroupMin')},"
    f" {saved_value('GroupMax')}]")


# What GROUP_RANGE gives for the range once the browser keeps it.
def shown_range(ends):
    return [*map(str, ends), *ends]


# Opens the Randomizer Settings page from the New Tab page, with the way to press a button.
def open_randomizer(page, press):
    press(page_button(RANDOMIZER_PAGE))
    page.wait_for(CATEGORIES, categories_with(AREAS))


# Opens the Randomizer Settings page in a new tab by the mouse.
def open_new_randomizer(page):
    page.click_element(PLUS)
    open_randomizer(page, page.click_element)


# Opens the category with the title by the list, with the way to press a button. The list first opens from its strip
# when the page is too small for it.
def open_category(page, title, press):
    button = category_button(title)

    if page.value(f"{IS_VISIBLE}({strip_of(PANEL)})"):
        press(shown(page, strip_of(PANEL)))
        page.wait_for(f"{IS_VISIBLE}({button})", True)

    press(shown(page, button))
    page.wait_for(CATEGORIES, categories_with(title))


# The middle of the box of the number once it lies in the middle of the page.
def middle_of(page, name):
    page.value(f"{control_of(name)}.scrollIntoView({{ block: 'center' }})")
    return page.area_of(control_of(name)).center


# Clicks the switch or the option with the name, which is then on or off as told.
def click_control(page, name, is_on):
    page.click_element(shown(page, control_of(name)))
    page.wait_for(value_of(name), is_on)


# Presses the element in the long description of the row with the name, which then shows whole or cut as told. Waits
# first, because the page would drop a tap right after another one at the same place as the second one of a double tap.
def press_in_description(page, name, press, element, is_open):
    time.sleep(SETTLE_SECONDS)
    press(shown(page, element))
    page.wait_for(f"{button_of(name)}.ariaExpanded", json.dumps(is_open))


# Opens the long description of the row with the name by its button.
def open_description(page, name, press):
    press_in_description(page, name, press, button_of(name), True)


# Presses Enter on the button of the long description of the row with the name, which then shows whole or cut as told.
# Leaves the window where it is before the press.
def press_enter_in_description(page, name, is_open):
    page.value(f"{button_of(name)}.focus({{ preventScroll: true }})")
    page.press_key("Enter")
    page.wait_for(f"{button_of(name)}.ariaExpanded", json.dumps(is_open))


# Goes through the choices of the dropdown with the name by the key until it has the choice.
def choose(page, name, choice, key):
    page.value(f"{control_of(name)}.focus()")
    repeat_until(page, f"{value_of(name)} === {json.dumps(choice)}", lambda: page.press_key(key))


# Turns the randomization off and lets the levels be random, which disables most settings.
def disable_most(page):
    open_category(page, AREA_GROUPS, page.click_element)
    click_control(page, NO_RANDOMIZATION, True)
    open_category(page, LEVELS, page.click_element)
    choose(page, SCALE_MODE, CHOSEN_SCALE_MODE, "ArrowDown")
