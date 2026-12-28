# The check of what the browser tells a screen reader of the Randomizer Settings page, in a real browser, for
# browser_subpath.py. The accessibility tree holds a name for every control that no other one of the open category has,
# the description of its setting, its value, whether it is disabled, and the limits of a number. The check compares each
# with the texts that the page shows.
import re
import struct

from browser_app import wait_for_start
from browser_category_parts import RANDOMIZER_CATEGORIES
from browser_randomizer_parts import (AREA_GROUPS, CONTROL_COUNTS, CONTROLS, COUNTS, LEVELS, PROBABILITY, RANDOMIZE,
    SPAWN_GROUPS, open_category, open_randomizer)
from cases.border_cases import MAIN_PART

# The roles of the controls in the tree, and those of the groups around some of them.
NUMBER = "spinbutton"
DROPDOWN = "combobox"
CONTROL_ROLES = (NUMBER, "switch", "radio", DROPDOWN)
GROUP_ROLES = ("group", "radiogroup")

# The groups that the tree holds beside those of the category: the one of the tabs in the strip, and the main part of
# the page, which holds the category.
OUTER_GROUPS = ("Open tabs", MAIN_PART)

# What the page shows of each control: its role, its name from the label of its row, its caption and its unit, the
# description of its row, its value and whether it is disabled.
SHOWN = f"""{CONTROLS}.map(control => {{
    const row = control.closest('.setting-row');
    const part = control.closest('.row-part, .rarity-weight');
    const caption = part?.querySelector('.row-part-caption, .rarity-caption').textContent;
    const unit = control.closest('.number-place')?.querySelector('.number-unit')?.textContent;
    const isNumber = control.type === 'text';
    return {{
        role: isNumber ? '{NUMBER}' : control.localName === 'select' ? '{DROPDOWN}'
            : control.type === 'radio' ? 'radio' : 'switch',
        name: row.querySelector('.setting-label').textContent + (caption === undefined ? '' : `: ${{caption}}`)
            + (unit === undefined ? '' : ` (${{unit}})`),
        description: row.querySelector('.setting-description').innerText,
        value: isNumber ? control.value : control.selectedOptions?.[0].text ?? String(control.checked),
        is_disabled: control.disabled,
    }};
}})"""

# How many groups the category has around its controls: one of the options of each kind, and one of the weights, whose
# description counts for each of them.
GROUP_COUNTS = {AREA_GROUPS: 1, SPAWN_GROUPS: 1, PROBABILITY: 2}
WEIGHTS = "Weight Of Each Rarity"

# The least and the greatest number of some controls at a first start, by their category. The levels go up to 80 while
# the switch of the level cap is off, and a maximum goes down to its minimum.
LIMITS = {
    RANDOMIZE: {"Random Seed: Seed": (0, 999999999)},
    SPAWN_GROUPS: {"Randomized Group Size (Bosses): Maximum": (3, 99), "Bosses Everywhere: Percentage": (1, 100),
        "Minimum Level For Rare Pals: Rarity 8+": (1, 80), "Max Cage Rarity": (1, 20)},
    PROBABILITY: {f"{WEIGHTS}: Rarity 20": (0, 9999), "Night-Only Weight Multiplier": (0, 99999)},
    LEVELS: {"Dungeon": (0, 9999), "Level Cap: Level": (1, 999), "Level Range: Maximum": (1, 80)},
    COUNTS: {"Predator": (0, 999), "Count Min/Max: Minimum": (0, 99)},
}


# The text without its spaces and without the marks of a list, which the tree and the page put in differently.
def bare(text):
    return re.sub(r"[\s\u2022]", "", text)


# The value of the property of the node, or None.
def property_of(node, name):
    return next((held["value"].get("value") for held in node.get("properties", []) if held["name"] == name), None)


# The text of the node under the key, or an empty one.
def text_of(node, key):
    return str(node.get(key, {}).get("value", ""))


# What the tree holds of the control beside what the page shows of it, both under the same keys.
def told(node):
    role = text_of(node, "role")
    value = text_of(node, "value") if role in (NUMBER, DROPDOWN) else str(property_of(node, "checked"))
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


# Checks that the tree holds of each control what the page shows. The description of a group counts for its controls.
def check_contents(page, results, title, controls, groups):
    held = {text_of(node, "name"): told(node) for node in controls}
    shared = {text_of(node, "name"): bare(text_of(node, "description")) for node in groups}
    wrong = []

    for control in page.value(SHOWN):
        expected = {**control, "description": bare(control["description"])}
        found = held.get(control["name"], {})
        group = control["name"].partition(":")[0]

        if not found.get("description") and group == WEIGHTS:
            found = {**found, "description": shared.get(group)}

        if found != expected:
            wrong.append((expected, found))

    results.check(f"Contents of {title} in the accessibility tree", not wrong,
        f"what the page shows and what the tree holds of {len(wrong)} controls: {wrong}")


# The number as Chromium keeps a limit in the tree, in single precision, which rounds one of more than seven digits.
def kept(number):
    return struct.unpack("f", struct.pack("f", number))[0]


# Checks that the tree holds the limits of each number, and those of LIMITS.
def check_limits(results, title, controls):
    limits = {text_of(node, "name").removesuffix(" (%)"): (property_of(node, "valuemin"), property_of(node, "valuemax"),
        text_of(node, "value")) for node in controls if text_of(node, "role") == NUMBER}
    wrong = {name: held for name, held in limits.items()
        if None in held or not held[0] <= float(held[2] or "nan") <= held[1]}
    results.check(f"Limits of {title} in the accessibility tree", not wrong,
        f"{len(limits)} numbers, and these lie outside their limits or have none: {wrong}")
    expected = {name: tuple(map(kept, limits_of)) for name, limits_of in LIMITS.get(title, {}).items()}
    found = {name: limits.get(name, ())[:2] for name in expected}
    results.check(f"Known limits of {title}", found == expected, f"the tree holds {found}, expected {expected}")


# Runs every check of this file on the page once the app runs.
def check_randomizer_names(page, results):
    wait_for_start(page)
    open_randomizer(page, page.click_element)

    for title in RANDOMIZER_CATEGORIES:
        open_category(page, title, page.click_element)
        controls = page.nodes_of(*CONTROL_ROLES)
        groups = [node for node in page.nodes_of(*GROUP_ROLES) if text_of(node, "name") not in OUTER_GROUPS]
        check_names(results, title, controls, groups)
        check_contents(page, results, title, controls, groups)
        check_limits(results, title, controls)
