# The checks of the disabled settings of the Randomizer Settings page in a real browser, for browser_subpath.py. A
# change of one setting disables and enables the settings that depend on it at once, which keep their values. A disabled
# setting stays readable, and neither a click nor a drag nor a key changes it.
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from browser_app import SETTLE_SECONDS, wait_for_start
from browser_category_parts import RANDOMIZER_CATEGORIES
from browser_contrast import LINE_CONTRAST, TEXT_CONTRAST, contrast_of
from browser_page import Page, shown
from browser_randomizer_looks import BAR_COUNT, SWITCH, bars_of, states_of, texts_of
from browser_randomizer_parts import (ADDITIONAL, ALL_SPECIES, AREA_GROUPS, CONTROLS, COUNTS, DISABLED, DRAG,
    GROUP_MAXIMUM, GROUP_MINIMUM, LEVELS, NAME_OF, NO_RANDOMIZATION, PROBABILITY, RANDOMIZE, SAVED, SPAWN_GROUPS,
    VALUES, WEIGHTS, choose, click_control, control_of, disable_most, open_category, open_randomizer)
from cases.randomizer_cases import (CAP_LEVEL, CHOSEN_SCALE_MODE, FIRST_SCALE_MODE, LEAST_WEIGHT, LEVEL_CAP,
    RANDOM_WEIGHTS, RARITY_WEIGHTS, SCALE_MODE)
from driver.point import Point

# The settings that several changes or a first start name.
SEED = "Random Seed: Seed"
SEED_LOCK = "Random Seed: Lock Seed"
CUSTOM_GROUPS = "Custom Groups Count (Per Area)"
CUSTOM_GROUPS_COUNT = f"{CUSTOM_GROUPS}: Groups Count"
VANILLA_ADDED = "Add To Vanilla With Probability"
VANILLA_ADDED_SHARE = f"{VANILLA_ADDED}: Percentage"
VANILLA_FILTER = "Filter Vanilla Before Adding"
RARE_SOLO = "Rare (8+) Pals Always Solo"
RARE_SANITY = "Rare (8+) Pals Sanity"
GLOBAL_RARITY = "Equalize Global Rarity"
VANILLA_BOSS_LEVELS = "Enforce Vanilla w/Boss Levels"

# The settings that a change disables or enables together.
GROUP_SIZES = (GROUP_MINIMUM, GROUP_MAXIMUM, "Randomized Group Size (Bosses): Minimum",
    "Randomized Group Size (Bosses): Maximum")
GROUP_RULES = ("Boss Groups Are All Bosses", RARE_SOLO, "Allow Mixed Pal/Human Groups", "Non-Aggro Human Sanity",
    "Flying Pal Sanity")
BASE_COUNT = ("Base Count: Minimum", "Base Count: Maximum")
WEIGHT_RULES = ("Group Weight Mode", "Convert Weights To Percentages", "Prioritize Boss Rarity")
WEIGHT_RANGE = (LEAST_WEIGHT, f"{RANDOM_WEIGHTS}: Maximum")
LEVEL_SCALES = ("Overworld", "Dungeon", "Overworld Boss", "Dungeon Boss", "Predator", "Cage", "w/Boss Level Scale")
LEVEL_RANGE = ("Level Range: Minimum", "Level Range: Maximum")
OVERWORLD = ("Overworld Pals", "Solo Spawns", "Global Spawns")

# The disabled settings of a first start by their category, which facts about the randomizer of version 2.16.6 give.
AT_FIRST = {
    **dict.fromkeys(RANDOMIZER_CATEGORIES, frozenset()),
    RANDOMIZE: {SEED},
    AREA_GROUPS: {CUSTOM_GROUPS_COUNT, VANILLA_ADDED_SHARE, VANILLA_FILTER, "Filter Vanilla Before Merging"},
    SPAWN_GROUPS: {RARE_SANITY},
    PROBABILITY: {GLOBAL_RARITY, *WEIGHT_RANGE},
    LEVELS: {CAP_LEVEL, VANILLA_BOSS_LEVELS, *LEVEL_RANGE},
}

# The keys that change a control.
CHANGING_KEYS = ("ArrowUp", "ArrowDown", "Space")

# The least number of disabled controls that the page has after disable_most.
LEAST_DISABLED = 60


# A change of the page: what it is, the category in which the user makes and takes it back, the two ways to do so, and
# the settings that it then disables and enables, by their category.
@dataclass(frozen=True)
class _Change:
    name: str
    category: str
    make: Callable[[Page], None]
    take_back: Callable[[Page], None]
    disables: Mapping[str, tuple[str, ...]]
    enables: Mapping[str, tuple[str, ...]]


# The change of the switch with the name, which is on or off at first, or of each of the switches.
def switch_change(category, is_on, names, disables, enables):
    # Gives each of the switches the state.
    def turn(page, state):
        for name in names:
            click_control(page, name, state)

    return _Change(f"{' and '.join(names)} turned {'off' if is_on else 'on'}", category,
        lambda page: turn(page, not is_on), lambda page: turn(page, is_on), disables, enables)


# The change from the option of a first start to the other one of its group.
def option_change(category, first, name, disables, enables):
    return _Change(f"{name} chosen", category, lambda page: click_control(page, name, True),
        lambda page: click_control(page, first, True), disables, enables)


# The changes, one after the other, each from the state of a first start.
CHANGES = (
    switch_change(RANDOMIZE, False, [SEED_LOCK], {}, {RANDOMIZE: (SEED,)}),
    switch_change(RANDOMIZE, True, ["Cages"],
        {SPAWN_GROUPS: ("Allow Caged Humans", "Max Cage Rarity"), LEVELS: ("Cage",)}, {}),
    switch_change(RANDOMIZE, True, OVERWORLD,
        {SPAWN_GROUPS: ("Bosses Everywhere", "Bosses Everywhere: Percentage"),
            ADDITIONAL: ("Nocturnal Pals Are Night-Only (Overworld)",)}, {}),
    switch_change(AREA_GROUPS, False, [VANILLA_ADDED], {PROBABILITY: ("Night-Only Weight Multiplier",)},
        {AREA_GROUPS: (VANILLA_ADDED_SHARE, VANILLA_FILTER), LEVELS: (VANILLA_BOSS_LEVELS,)}),
    option_change(AREA_GROUPS, ALL_SPECIES, CUSTOM_GROUPS, {},
        {AREA_GROUPS: (CUSTOM_GROUPS_COUNT,), PROBABILITY: (GLOBAL_RARITY,)}),
    option_change(AREA_GROUPS, ALL_SPECIES, NO_RANDOMIZATION,
        {RANDOMIZE: (SEED_LOCK,), AREA_GROUPS: (VANILLA_ADDED, "Merge Vanilla"), COUNTS: BASE_COUNT,
            LEVELS: ("w/Boss Level Scale",)},
        {LEVELS: (VANILLA_BOSS_LEVELS,)}),
    option_change(SPAWN_GROUPS, "Randomized", "Vanilla-Based",
        {SPAWN_GROUPS: (*GROUP_SIZES, *GROUP_RULES), COUNTS: BASE_COUNT}, {LEVELS: (VANILLA_BOSS_LEVELS,)}),
    switch_change(SPAWN_GROUPS, True, [RARE_SOLO], {}, {SPAWN_GROUPS: (RARE_SANITY,)}),
    option_change(PROBABILITY, RARITY_WEIGHTS, RANDOM_WEIGHTS, {PROBABILITY: (*WEIGHTS, *WEIGHT_RULES)},
        {PROBABILITY: WEIGHT_RANGE}),
    switch_change(LEVELS, False, [LEVEL_CAP], {}, {LEVELS: (CAP_LEVEL,)}),
    _Change("Random levels chosen", LEVELS, lambda page: choose(page, SCALE_MODE, CHOSEN_SCALE_MODE, "ArrowDown"),
        lambda page: choose(page, SCALE_MODE, FIRST_SCALE_MODE, "ArrowUp"), {LEVELS: LEVEL_SCALES},
        {LEVELS: LEVEL_RANGE}),
)


# Checks under the name that the open category disables exactly the settings.
def check_disabled(page, results, name, expected):
    results.check_value(page, name, f"{DISABLED}.sort()", sorted(expected))


# Makes the change, and checks at once in its category and then in each other one that it touches which settings are
# disabled and that they keep their values. Takes the change back, which gives its category the first state again.
def check_change(page, results, change):
    touched = [change.category, *({*change.disables, *change.enables} - {change.category})]
    values = {}

    for title in (*touched[1:], change.category):
        open_category(page, title, page.click_element)
        values[title] = page.value(VALUES)

    change.make(page)

    for title in touched:
        if title != change.category:
            open_category(page, title, page.click_element)

        expected = (AT_FIRST[title] - {*change.enables.get(title, ())}) | {*change.disables.get(title, ())}
        check_disabled(page, results, f"{change.name}: disabled settings of {title}", expected)
        now = page.value(VALUES)
        lost = [name for name in expected if now[name] != values[title][name]]
        results.check(f"{change.name}: values kept in {title}", not lost,
            f"disabled settings with another value: {lost}")

    open_category(page, change.category, page.click_element)
    change.take_back(page)
    check_disabled(page, results, f"{change.name} and taken back", AT_FIRST[change.category])


# Checks that the texts and values of the disabled settings of the open category have the contrast of a text with what
# lies behind them, and that a disabled switch or option tells its state by the contrast of a line.
def check_contrast(page, results, title):
    texts = [look for look in texts_of(page) if look.is_disabled]
    faint = [look for look in texts
        if look.opacity != 1 or contrast_of(look.color, look.behind) < TEXT_CONTRAST]
    least = min((contrast_of(look.color, look.behind) for look in texts), default=None)
    results.check(f"Disabled texts readable in {title}", len(texts) > 0 and not faint,
        f"the least contrast of {len(texts)} texts is {least}, and these are too faint: {faint}")
    states = [look for look in states_of(page) if look.is_disabled]
    hidden = [look for look in states if not shows_state(look)]
    results.check(f"Disabled switches and options tell their state in {title}", not hidden,
        f"of {len(states)}, these do not: {hidden}")


# Whether the line of the switch or option stands out from the page, and the thumb of a switch or the filling of an
# option that is on from what lies behind it.
def shows_state(look):
    if contrast_of(look.line, look.behind) < LINE_CONTRAST:
        return False

    if look.kind == SWITCH:
        return contrast_of(look.thumb, look.filling) >= LINE_CONTRAST

    return (contrast_of(look.filling, look.behind) >= LINE_CONTRAST) == look.is_on


# Clicks and drags each of the controls and clicks its name, and then gives it each key that would change it.
def use_controls(page, names):
    for name in names:
        control = control_of(name)
        start = page.area_of(shown(page, control)).center
        page.click(start)
        page.drag_by_mouse(start, Point(start.left + DRAG, start.top))

        if page.value(f"{control}.labels.length > 0"):
            page.click(page.area_of(shown(page, f"{control}.labels[0]")).center)

    for name in names:
        page.value(f"(document.activeElement.blur(), {control_of(name)}.focus())")

        for key in CHANGING_KEYS:
            page.press_key(key)


# Checks that no click, drag or key changes a disabled setting of the open category or gives it the focus.
def check_use(page, results, title, names):
    before = page.value(f"[{VALUES}, {SAVED}]")
    use_controls(page, names)
    time.sleep(SETTLE_SECONDS)
    after = page.value(f"[{VALUES}, {SAVED}]")
    changed = [name for name, value in before[0].items() if after[0][name] != value]
    results.check(f"Disabled settings unchanged in {title}", after == before,
        f"a click, a drag and the keys {CHANGING_KEYS} on each of {len(names)} changed {changed}, saved: {after[1]}")
    focused = page.value(f"{CONTROLS}.filter(control => control === document.activeElement).map({NAME_OF})")
    results.check(f"No focus on a disabled setting in {title}", not focused, f"the focus is on {focused}")


# Checks the bars of the disabled weights of the open category.
def check_bars(page, results):
    bars = bars_of(page)
    passed = [bar.is_disabled and bar.has_area and contrast_of(bar.color, bar.track) >= LINE_CONTRAST for bar in bars]
    results.check("Bars of the disabled weights", len(passed) == BAR_COUNT and all(passed),
        f"the bars are {bars}")


# Checks the disabled settings of every category while most are disabled.
def check_disabled_settings(page, results):
    disable_most(page)
    count = 0

    for title in RANDOMIZER_CATEGORIES:
        open_category(page, title, page.click_element)
        names = page.value(DISABLED)
        count += len(names)

        if names:
            check_contrast(page, results, title)
            check_use(page, results, title, names)
            page.save_screenshot(f"Randomizer-disabled-{title}")

        if title == PROBABILITY:
            check_bars(page, results)

    results.check("Many disabled settings", count >= LEAST_DISABLED,
        f"the page had {count}, expected at least {LEAST_DISABLED}")


# Runs every check of this file on the page once the app runs.
def check_randomizer_disabled(page, results):
    wait_for_start(page)
    open_randomizer(page, page.click_element)

    for title in RANDOMIZER_CATEGORIES:
        open_category(page, title, page.click_element)
        check_disabled(page, results, f"Disabled settings of {title} at first", AT_FIRST[title])

    for change in CHANGES:
        check_change(page, results, change)

    check_disabled_settings(page, results)
