# The check of what the browser tells a screen reader of the Randomizer Settings page, in a real browser, for
# browser_subpath.py. The accessibility tree holds a name for every control that no other one of the open category has,
# the whole description of its setting, its value, whether it is disabled, and the limits of a number. The check
# compares each with the texts that the page shows once every long description is open. The tree has to hold the same
# before that. It also holds the link of each long description, with its word, the name of the setting and whether it is
# expanded.
import re
import struct

from browser_app import wait_for_start
from browser_category_parts import RANDOMIZER_CATEGORIES
from browser_randomizer_parts import (ADDITIONAL, AREA_GROUPS, CONTROL_COUNTS, CONTROLS, COUNTS, GROUP_ROLE, LEVELS,
    LINK_COUNTS, LINK_SELECTOR, LINKS, NUMBER_ROLE, PERCENT_UNIT, PROBABILITY, SPAWN_GROUPS, SWITCH_ROLE, WEIGHT_ROW,
    WEIGHTS, open_category, open_randomizer)
from cases.border_cases import MAIN_PART
from cases.randomizer_cases import CAP_LEVEL, LESS, MORE
from driver.role import Role

# The roles of the controls in the tree, and those of the groups around some of them.
OPTION_ROLE = "radio"
DROPDOWN_ROLE = Role.COMBO_BOX.value
CONTROL_ROLES = (NUMBER_ROLE, SWITCH_ROLE, GROUP_ROLE, OPTION_ROLE, DROPDOWN_ROLE)
GROUP_ROLES = ("group", "radiogroup")

# The groups that the tree holds beside those of the category: the one of the tabs in the strip, and the main part of
# the page, which holds the category.
OUTER_GROUPS = ("Open tabs", MAIN_PART)

# What the page shows of each control: its role, its name from the label of its row, its caption and its unit, the
# description of its row without the word of its link and with the warning below it, its value and whether it is
# disabled.
SHOWN = f"""{CONTROLS}.map(control => {{
    const row = control.closest('.setting-row');
    const part = control.closest('.row-part, .rarity-weight');
    const caption = part?.querySelector('.row-part-caption, .rarity-caption').textContent;
    const unit = control.closest('.number-place')?.querySelector('.number-unit')?.textContent;
    const group = control.closest('.member-group');
    const warning = group?.querySelector('.warning-block > span:last-child')?.innerText ?? '';
    const isNumber = control.type === 'text';
    return {{
        role: isNumber ? '{NUMBER_ROLE}' : control.localName === 'select' ? '{DROPDOWN_ROLE}'
            : control.type === 'radio' ? '{OPTION_ROLE}' : group === null ? '{SWITCH_ROLE}' : '{GROUP_ROLE}',
        name: row.querySelector('.setting-label').textContent + (caption === undefined ? '' : `: ${{caption}}`)
            + (unit === undefined ? '' : ` (${{unit}})`),
        description: [...row.querySelectorAll('.setting-description > :not({LINK_SELECTOR})')]
            .map(part => part.innerText).join('') + warning,
        value: isNumber ? control.value : control.selectedOptions?.[0].text ?? String(control.checked),
        is_disabled: control.disabled,
    }};
}})"""

# The names of the settings of the category with a long description.
LONG_NAMES = f"{LINKS}.map(link => link.closest('.setting-row').querySelector('.setting-label').textContent)"

# How many groups the category has around its controls: one of the options of each kind, and one of the weights.
GROUP_COUNTS = {AREA_GROUPS: 1, SPAWN_GROUPS: 1, PROBABILITY: 2}

# The least and the greatest number of some controls at a first start, by their category. The levels go up to 80 while
# the switch of the level cap is off, and a maximum goes down to its minimum.
LIMITS = {
    SPAWN_GROUPS: {"Randomized Group Size (Bosses): Maximum": (3, 99), "Bosses Everywhere: Percentage": (1, 100),
        "Minimum Level For Rare Pals: Rarity 8+": (1, 80), "Max Cage Rarity": (1, 20)},
    PROBABILITY: {WEIGHTS[-1]: (0, 9999), "Night-Only Weight Multiplier": (0, 99999)},
    LEVELS: {"Dungeon": (0, 9999), CAP_LEVEL: (1, 999), "Level Range: Maximum": (1, 80)},
    COUNTS: {"Predator": (0, 999), "Count Min/Max: Minimum": (0, 99)},
    ADDITIONAL: {"Random Seed: Seed": (0, 999999999)},
}


# The text without its spaces and without the marks of a list, which the tree and the page put in differently. The text
# of a long description in the tree marks each item of a list with a hyphen.
def bare(text):
    return re.sub(r"\s-\s|[\s\u2022]", "", text)


# The value of the property of the node, or None.
def property_of(node, name):
    return next((held["value"].get("value") for held in node.get("properties", []) if held["name"] == name), None)


# The text of the node under the key, or an empty one.
def text_of(node, key):
    return str(node.get(key, {}).get("value", ""))


# What the tree holds of the control beside what the page shows of it, both under the same keys.
def told(node):
    role = text_of(node, "role")
    value = text_of(node, "value") if role in (NUMBER_ROLE, DROPDOWN_ROLE) else str(property_of(node, "checked"))
    return {"role": role, "name": text_of(node, "name"), "description": bare(text_of(node, "description")),
        "value": value, "is_disabled": property_of(node, "disabled") is True}


# Checks the names of the controls and of the groups.
def check_names(results, title, controls, groups):
    names = [text_of(node, "name") for node in controls]
    repeated = sorted({name for name in names if names.count(name) > 1})
    results.check(f"Names of {title} in the accessibility tree",
        len(names) == CONTROL_COUNTS[title] and all(names) and not repeated,
        f"{len(names)} controls, expected {CONTROL_COUNTS[title]}, names of several controls: {repeated}")
    named = [text_of(node, "name") for node in groups]
    results.check(f"Groups of {title} in the accessibility tree", len(named) == GROUP_COUNTS.get(title, 0)
        and all(named) and len(set(named)) == len(named), f"the names of the groups: {named}")


# What the page shows of the control, and what the tree holds of it. held is what the tree holds of each control and
# shared the description of each group in the tree, both by their names. That of the weights counts for each of them.
def contents_of(control, held, shared):
    expected = {**control, "description": bare(control["description"])}
    found = held.get(control["name"], {})
    group = control["name"].partition(":")[0]

    if not found.get("description") and group == WEIGHT_ROW:
        found = {**found, "description": shared.get(group)}

    return expected, found


# Checks that the tree holds of each control what the page shows.
def check_contents(page, results, state, controls, groups):
    held = {text_of(node, "name"): told(node) for node in controls}
    shared = {text_of(node, "name"): bare(text_of(node, "description")) for node in groups}
    contents = [contents_of(control, held, shared) for control in page.value(SHOWN)]
    wrong = [(expected, found) for expected, found in contents if found != expected]
    results.check(f"Contents of {state} in the accessibility tree", not wrong,
        f"what the page shows and what the tree holds of {len(wrong)} controls: {wrong}")


# The number as Chromium keeps a limit in the tree, in single precision, which rounds one of more than seven digits.
def kept(number):
    return struct.unpack("f", struct.pack("f", number))[0]


# Checks that the tree holds the limits of each number, and those of LIMITS.
def check_limits(results, title, controls):
    limits = {text_of(node, "name").removesuffix(PERCENT_UNIT): (property_of(node, "valuemin"),
        property_of(node, "valuemax"), text_of(node, "value"))
        for node in controls if text_of(node, "role") == NUMBER_ROLE}
    wrong = {name: held for name, held in limits.items()
        if None in held or not held[0] <= float(held[2] or "nan") <= held[1]}
    results.check(f"Limits of {title} in the accessibility tree", not wrong,
        f"{len(limits)} numbers, and these lie outside their limits or have none: {wrong}")
    expected = {name: tuple(map(kept, limits_of)) for name, limits_of in LIMITS.get(title, {}).items()}
    found = {name: limits.get(name, ())[:2] for name in expected}
    results.check(f"Known limits of {title}", found == expected, f"the tree holds {found}, expected {expected}")


# Checks that the tree holds the link of each long description under the word and the name of the setting, and whether
# it is expanded.
def check_links(page, results, title, word, is_open):
    names = page.value(LONG_NAMES)
    expected = sorted((f"{word} {name}", is_open) for name in names)
    found = sorted((text_of(node, "name"), property_of(node, "expanded")) for node in page.nodes_of(Role.BUTTON.value)
        if text_of(node, "name").startswith((f"{MORE} ", f"{LESS} ")))
    results.check(f"Links of {title} with the word {word!r} in the accessibility tree",
        len(names) == LINK_COUNTS[title] and found == expected,
        f"the tree holds {found}, expected {LINK_COUNTS[title]} links: {expected}")


# The controls and the groups of the open category in the tree.
def read_tree(page):
    groups = [node for node in page.nodes_of(*GROUP_ROLES) if text_of(node, "name") not in OUTER_GROUPS]
    return page.nodes_of(*CONTROL_ROLES), groups


# Runs every check of this file on the page once the app runs.
def check_randomizer_names(page, results):
    wait_for_start(page)
    open_randomizer(page, page.click_element)

    for title in RANDOMIZER_CATEGORIES:
        open_category(page, title, page.click_element)
        controls, groups = read_tree(page)
        check_names(results, title, controls, groups)
        check_limits(results, title, controls)
        check_links(page, results, title, MORE, False)
        page.value(f"{LINKS}.forEach(link => link.click())")
        page.wait_for(f"{LINKS}.every(link => link.ariaExpanded === 'true')", True)
        check_links(page, results, title, LESS, True)
        check_contents(page, results, f"{title} with short descriptions", controls, groups)
        check_contents(page, results, f"{title} with whole descriptions", *read_tree(page))
