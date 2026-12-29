# The checks of the order and the filters of the lists of areas and characters in a real browser, for
# browser_subpath.py: the user chooses an order and filters by mouse and by keyboard, sees and removes the active ones,
# and turns all matches on or off. The tiles show the symbol for an alpha and the word for their kind at the same places
# and as faded as their icons, and small windows show all of it.
import json

from browser_app import IS_VISIBLE, PLUS, TOLERANCE, is_focused
from browser_game_data import made_up_folder, start_without_files
from browser_key_presses import repeat_until
from browser_member_parts import (GROUPS, LABEL_OF, LAY_OUT_ALL, LAY_OUT_NEAR, MEMBER_SEARCH, OPEN_GROUPS, STATE_OF,
    TILES, TITLES, group_state, load_game, member_tile, open_group, reached, search_members)
from browser_menu import tab_at
from browser_page import NEXT_DRAWN, PAGE_HEIGHT, PAGE_WIDTH
from browser_randomizer_parts import AREAS, CATEGORY, SAVED, SPAWNS, open_category, open_randomizer
from browser_randomizer_sizes import OVERLAPS, WIDE_PARTS
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from made_up_game_files import (BOSS_PREFIX, KNOWN_ELEMENTS, NIGHT_PAL, PAL, PAL_ELEMENTS, PAL_WORK, SPAWNER,
    areas_archive, class_of, groups, own_icons, spawn, word)

# How many made-up Pals the archive has besides those of areas_archive. Each has an icon and a name of its own, one
# element type after the other, a rarity from 1 to 5, and is nocturnal when its number is a multiple of four.
MORE_PALS = 20
RARITIES = 5
NIGHT_STEP = 4

# The Pal whose name takes more lines than the others.
LONG_NUMBER = 6
LONG_NAME = " with a long name"

# The starts of the symbols of the alphas, the bosses of a tower and the predators, which half of the Pals have too,
# each with the start of their names. Only an alpha may have the same name as its Pal.
BOSS_STARTS = {BOSS_PREFIX: "", "GYM_": "Tower ", "PREDATOR_": "Wild "}

# The levels of the area for each range of the filter that the checks choose.
AREA_LEVELS = {"valley_low": (1, 8), "valley_high": (31, 38)}
LOW_RANGE = "1\N{EN DASH}10"

# The names of the groups with matches, and the title of the first Pal that the archive adds.
NORMAL = "Pals"
ALPHAS = "Alpha Pals"
TOWERS = "Tower Bosses"
PREDATORS = "Predators"
FIRST_TITLE = "Pal 0 of the check"

# The tools over the groups, and the parts of them.
TOOLS = f"{CATEGORY}.querySelector('.member-tools')"
ORDER = f"{TOOLS}.querySelector('.select-box')"
REVERSE = f"{TOOLS}.querySelector('.reverse-button')"
FILTERS = f"{TOOLS}.querySelector('.filter-button')"
PANEL = f"{TOOLS}.querySelector('.filter-panel')"
ACTIVE = f"[...{TOOLS}.querySelectorAll('.active-filter')]"
REMOVE_ALL = f"{TOOLS}.querySelector('.remove-filters')"
SWITCHES = f"[...{TOOLS}.querySelectorAll('.match-switch')]"
SWITCH_TEXTS = f"{SWITCHES}.map(button => button.textContent)"
RESULT = f"{TOOLS}.querySelector('.switch-result').textContent"

# What the page keeps of a list: its open groups, the search, the active filters, the order, whether it is turned around
# and whether the choice of the filters shows.
LAYOUT = f"""[{OPEN_GROUPS}, {MEMBER_SEARCH}.value, {ACTIVE}.map(button => button.ariaLabel), {ORDER}.value,
    {REVERSE}.ariaChecked, {PANEL} !== null]"""

# The titles of the tiles that a filter for nocturnal characters leaves in the group of the usual Pals, and their number
# in all four groups with a match. Those of the bosses of a tower and of the predators lack the first one.
NIGHT_TITLES = [NIGHT_PAL, *(f"Pal {number} of the check" for number in range(0, MORE_PALS, NIGHT_STEP))]
NIGHT_COUNT = 4 * len(NIGHT_TITLES) - 2

# The place of the symbol for an alpha in each tile that has one, its height, whether it has a picture that is wider
# than high or as wide, its strength and its tooltip, each once.
MARKS = f"""[...new Set({TILES}.map(tile => [tile, tile.querySelector('.alpha-mark')])
    .filter(([, mark]) => mark !== null).map(([tile, mark]) => {{
        const [outer, inner] = [tile, mark].map(part => part.getBoundingClientRect());
        const picture = mark.querySelector('img');
        const icon = getComputedStyle(mark.querySelector('.game-icon'));
        return JSON.stringify([Math.round(inner.left - outer.left), Math.round(inner.top - outer.top),
            Math.round(inner.height), picture?.naturalWidth > 0 && inner.width >= inner.height - {TOLERANCE},
            icon.opacity, mark.title]);
    }}))].map(JSON.parse)"""
MARK_HEIGHT = 16

# The tiles whose symbol for an alpha lies over their icon, their tick or a text.
COVERED_MARKS = f"""{TILES}.filter(tile => {{
    const mark = tile.querySelector('.alpha-mark')?.getBoundingClientRect();
    return mark !== undefined && [...tile.querySelectorAll('.member-icon, .member-title')]
        .map(part => part.getBoundingClientRect()).some(box => box.left < mark.right - {TOLERANCE}
            && mark.left < box.right - {TOLERANCE} && box.top < mark.bottom - {TOLERANCE}
            && mark.top < box.bottom - {TOLERANCE});
}}).map(tile => tile.ariaLabel)"""

# The words for the kinds, each once, their colors on tiles in each state, whether a contrast theme covers the line
# around them or leaves a color of the app to them, and the lines of tiles in which they stand at different heights.
KIND_WORDS = (f"[...new Set({TILES}.flatMap(tile => [...tile.querySelectorAll('.kind-word')])"
    ".map(part => part.textContent))]")
WORD_COLORS = f"""['on', 'off'].map(state => getComputedStyle({TILES}.filter(tile => {STATE_OF}(tile) === state)
    .map(tile => tile.querySelector('.kind-word')).find(part => part !== null)).color)"""
HAS_LOST_WORDS = f"""matchMedia('(forced-colors: active)').matches && [...{CATEGORY}.querySelectorAll('.kind-word')]
    .map(part => [part, part.closest('.member-tile')].map(shown => getComputedStyle(shown)))
    .some(([word, tile]) => word.forcedColorAdjust !== 'none' || word.color !== tile.color)"""
UNEVEN_LINES = f"""Object.values(Object.groupBy({TILES}, tile => tile.getBoundingClientRect().top))
    .filter(line => new Set(line.flatMap(tile => [...tile.querySelectorAll('.kind-word')])
        .map(part => Math.round(part.getBoundingClientRect().bottom))).size > 1).length"""

# The small windows in CSS pixels: the least one of the desktop app and a phone.
SMALL_WINDOWS = ((480, 360), (390, 844))


# The archive with Pals that differ in all that a filter looks for, with alphas, predators, bosses of a tower, and with
# areas of two ranges of levels.
def filters_archive():
    names = [f"{PAL}{number}" for number in range(MORE_PALS)]
    pals = {name: {"IsPal": 1, "Rarity": 1 + number % RARITIES, "ZukanIndex": 5 + number,
        "Nocturnal": int(number % NIGHT_STEP == 0), "ElementType1": 1 + number % len(KNOWN_ELEMENTS),
        **{f"WorkSuitability_{kind}": 1 for kind in PAL_WORK if number % 2 == 0}} for number, name in enumerate(names)}
    pals[names[0]] |= PAL_ELEMENTS
    bosses = {f"{start}{name}": {**pals[name], "IsBoss": 1, "ZukanIndex": 0}
        for start in BOSS_STARTS for name in names[::2]}
    areas = {f"Spawner/BP_PalSpawner_Sheets_{name}": (class_of(SPAWNER), groups((10, [spawn(pal, levels=levels)])))
        for pal, (name, levels) in zip(names, AREA_LEVELS.items(), strict=False)}
    texts = {f"PAL_NAME_{start}{name}": f"{word_before}Pal {number} of the check"
        f"{LONG_NAME if number == LONG_NUMBER else ''}" for start, word_before in {"": "", **BOSS_STARTS}.items()
        for number, name in enumerate(names)}
    return areas_archive(pals | bosses, None, areas, own_icons(names), texts)


# The checkbox of the value with the word among the filters.
def value_box(value):
    return (f"[...{PANEL}.querySelectorAll('.filter-value')].find(label => label.textContent === {json.dumps(value)})"
        ".querySelector('input')")


# Opens the choice of the filters or closes it.
def show_filters(page, is_shown):
    if page.value(f"{PANEL} !== null") != is_shown:
        page.click_element(reached(page, FILTERS))
        page.wait_for(f"{PANEL} !== null", is_shown)


# Clicks the value of a filter, which is then chosen or not as told, and waits until the lists follow it.
def click_value(page, value, is_chosen=True):
    page.click_element(reached(page, value_box(value)))
    page.wait_for(f"{value_box(value)}.checked", is_chosen)
    page.wait_for(f"({SWITCHES}.length > 0) === ({PANEL}.querySelector(':checked') !== null)", True)


# Removes all filters by the button for this.
def remove_all(page):
    page.click_element(reached(page, REMOVE_ALL))
    page.wait_for(f"[{ACTIVE}.length, {SWITCHES}.length > 0 === ({MEMBER_SEARCH}.value !== '')]", [0, True])


# Checks the orders that a list offers, and that the list follows the chosen one and its reverse.
def check_order(page, results):
    results.check_value(page, "Orders of the characters", f"[...{ORDER}.options].map(option => option.text)",
        [word("PalpediaNumber", "en"), "Name", "Rarity"])
    open_group(page, NORMAL, page.click_element)
    first = page.value(TITLES)
    page.value(f"{ORDER}.focus()")
    repeat_until(page, f"{ORDER}.value === 'Rarity'", lambda: page.press_key("ArrowDown"))
    results.check_value(page, "Common Pals first", f"{TITLES}[3]", FIRST_TITLE)
    page.click_element(REVERSE)
    results.check_value(page, "Rare Pals first in the reverse order", f"{TITLES}[0]", "Pal 4 of the check")
    page.click_element(REVERSE)
    page.value(f"{ORDER}.focus()")
    repeat_until(page, f"{ORDER}.value === 'Palpedia'", lambda: page.press_key("ArrowUp"))
    results.check_value(page, "Pals in the order of the game again", TITLES, first)


# Checks that a filter by the mouse shows only the matches in open groups, that the page names it, and that its removal
# opens the groups as before.
def check_filter(page, results):
    show_filters(page, True)
    results.check_value(page, "Picture beside each element type",
        f"[...{PANEL}.querySelectorAll('[data-filter=Element] img')].filter(image => image.naturalWidth > 0).length",
        len(KNOWN_ELEMENTS))
    page.save_screenshot("Filters-of-characters")
    click_value(page, "Nocturnal")
    results.check_value(page, "Nocturnal characters in open groups",
        f"[{OPEN_GROUPS}, {TITLES}.slice(0, {len(NIGHT_TITLES)})]", [[NORMAL, TOWERS, ALPHAS, PREDATORS], NIGHT_TITLES])
    click_value(page, "3")
    results.check_value(page, "Names of the active filters", f"{ACTIVE}.map(button => button.textContent.slice(0, -1))",
        ["Nocturnal", "Rarity 3"])
    results.check_value(page, "Characters that match both filters", TITLES,
        [f"{start}Pal 12 of the check" for start in ("", "Tower ", "", "Wild ")])
    page.save_screenshot("Two-filters")
    page.click_element(reached(page, f"{ACTIVE}[0]"))
    results.check_value(page, "One filter left", f"[{ACTIVE}.length, {is_focused(FILTERS)}]", [1, True])
    remove_all(page)
    results.check_value(page, "Groups as before the filters", OPEN_GROUPS, [NORMAL])


# Checks that the keyboard alone opens the filters, chooses one, turns the matches off and removes the filter.
def check_keyboard(page, results):
    show_filters(page, False)
    page.value(f"{FILTERS}.focus()")
    page.press_key("Enter")
    page.wait_for(f"{PANEL} !== null", True)
    repeat_until(page, is_focused(value_box("Nocturnal")), lambda: page.press_key("Tab"))
    page.press_key("Space")
    page.wait_for(f"{ACTIVE}.length", 1)
    repeat_until(page, is_focused(f"{SWITCHES}[1]"), lambda: page.press_key("Tab"))
    page.press_key("Space")
    results.check_value(page, "Matches turned off by the keyboard", f"new Set({TILES}.map({STATE_OF})).size", 1)
    results.check_value(page, "Focus on the button without a match left", is_focused(f"{SWITCHES}[1]"), True)
    page.press_key("Tab", 8)
    page.press_key("Space")
    results.check_value(page, "Matches turned on by the keyboard", f"{TILES}.every(tile => {STATE_OF}(tile) === 'on')",
        True)
    page.value(f"{REMOVE_ALL}.focus()")
    page.press_key("Enter")
    results.check_value(page, "Filters removed by the keyboard", f"[{ACTIVE}.length, {is_focused(FILTERS)}]", [0, True])


# Checks that the buttons turn every match on or off, also in a closed group, and no other member, that they say how
# many they change, and that a screen reader hears it.
def check_switches(page, results):
    click_value(page, "Nocturnal")
    results.check_value(page, "Members that the buttons change", SWITCH_TEXTS,
        ["Turn on all matches (0)", f"Turn off all matches ({NIGHT_COUNT})"])
    open_group(page, ALPHAS, page.click_element, is_open=False)
    page.click_element(reached(page, f"{SWITCHES}[1]"))
    results.check_value(page, "Result of the button", f"[{RESULT}, {SWITCHES}[1].ariaDisabled]",
        [f"Turned off: {NIGHT_COUNT}", "true"])
    page.save_screenshot("Matches-turned-off")
    remove_all(page)
    results.check_value(page, "Groups after the button", f"[{group_state(NORMAL)}, {group_state(ALPHAS)}]",
        ["mixed", "mixed"])
    results.check_value(page, "Only the nocturnal Pals off", f"""{TILES}.filter(tile => {STATE_OF}(tile) === 'off')
        .map(tile => tile.querySelector('.member-title').textContent)""", NIGHT_TITLES)
    click_value(page, "Nocturnal")
    page.click_element(reached(page, f"{SWITCHES}[0]"))
    page.wait_for(f"{TILES}.every(tile => {STATE_OF}(tile) === 'on')", True)
    remove_all(page)
    results.check_value(page, "Groups on again", f"[{group_state(NORMAL)}, {group_state(ALPHAS)}]", ["on", "on"])


# Checks that a tile that the user turns off stays while only those that are on show, until the order changes.
def check_hold(page, results):
    click_value(page, "On")
    before = page.value(TITLES)
    page.click_element(reached(page, member_tile(FIRST_TITLE)))
    results.check_value(page, "Tile that was turned off at its place",
        f"[{TITLES}, {STATE_OF}({member_tile(FIRST_TITLE)})]", [before, "off"])
    page.click_element(reached(page, REVERSE))
    results.check_value(page, "Tile gone after another order", f"{TILES}.length", len(before) - 1)
    page.click_element(REVERSE)
    remove_all(page)
    page.click_element(reached(page, member_tile(FIRST_TITLE)))
    page.wait_for(group_state(NORMAL), "on")


# Checks the symbol for an alpha and the words for the kinds on tiles that are on and on those that are off, in the
# usual look and in a contrast theme.
def check_marks(page, results):
    groups_with_marks = (PREDATORS, ALPHAS, TOWERS)

    for label in groups_with_marks:
        open_group(page, label, page.click_element)

    reached(page, f"{GROUPS}.find(group => {LABEL_OF}(group) === '{ALPHAS}')")
    page.click_element(reached(page, f"{TILES}.find(tile => tile.querySelector('.kind-word') !== null)"))
    alpha = word("Alpha", "en")
    page.wait_for(f"{MARKS}.every(([, , , hasPicture]) => hasPicture)", True)
    marks = page.value(MARKS)
    results.check("Symbols for an alpha", {tuple(mark[2:]) for mark in marks}
        == {(MARK_HEIGHT, True, "1", alpha), (MARK_HEIGHT, True, "0.6", alpha)} and len({tuple(mark[:2])
        for mark in marks}) == 1, f"the places, heights, pictures, strengths and tooltips: {marks}")
    results.check_value(page, "Nothing under the symbol for an alpha", COVERED_MARKS, [])
    results.check_value(page, "Words for the kinds", KIND_WORDS, [word("TowerBoss", "en"), word("Predator", "en")])
    colors = page.value(WORD_COLORS)
    results.check("Words for the kinds fainter while off", colors[0] != colors[1], f"the colors on and off: {colors}")
    results.check_value(page, "Words for the kinds at one height in each line", UNEVEN_LINES, 0)
    results.check_value(page, "Name of an alpha for a screen reader", f"{TILES}.some(tile => tile.ariaLabel ==="
        f" {json.dumps(f'{FIRST_TITLE}, {BOSS_PREFIX}{PAL}0, {alpha}')})", True)

    for has_theme in (False, True):
        page.emulate_contrast_theme(has_theme)
        look = "in-a-contrast-theme" if has_theme else "in-the-usual-look"
        results.check_value(page, f"Symbol and word visible {look}",
            f"[...{CATEGORY}.querySelectorAll('.alpha-mark img, .kind-word')].every({IS_VISIBLE})", True)
        results.check_value(page, f"No word lost {look}", HAS_LOST_WORDS, False)
        page.save_screenshot(f"Marks-{look}")

    page.emulate_contrast_theme(False)

    for label in groups_with_marks:
        open_group(page, label, page.click_element, is_open=False)


# Checks that small windows with text of the usual and of double size show the filters whole, with active ones.
def check_small_windows(page, results, title, *values):
    show_filters(page, True)

    for value in values:
        click_value(page, value)

    page.value(LAY_OUT_ALL)

    for size in SMALL_WINDOWS:
        page.set_size(*size)

        for pixels in (STANDARD, LARGE):
            page.set_text_size(pixels)
            results.check_value(page, f"Filters of {title} whole in a window of {size} with text of {pixels} pixels",
                f"[{WIDE_PARTS}, {CUT_TEXTS}, {OVERLAPS}]", [[], [], []])
            reached(page, FILTERS)
            page.save_screenshot(f"Filters-{title}-{size[0]}-{pixels}")

    page.value(LAY_OUT_NEAR)
    remove_all(page)
    page.set_text_size(STANDARD)
    page.set_size(PAGE_WIDTH, PAGE_HEIGHT)
    page.wait_for(f"{TOOLS}.clientWidth > {PAGE_WIDTH / 2}", True)
    page.value(NEXT_DRAWN)


# Checks the order, a filter and the search of the areas, which finds one by a character that spawns there.
def check_areas(page, results):
    open_category(page, AREAS, page.click_element)
    results.check_value(page, "Orders of the areas", f"[...{ORDER}.options].map(option => option.text)",
        ["Name", "Lowest level"])
    results.check_value(page, "Areas without the filters of the characters", f"{ACTIVE}.length", 0)
    show_filters(page, True)
    page.save_screenshot("Filters-of-areas")
    click_value(page, LOW_RANGE)
    results.check_value(page, "Areas with low levels",
        f"['valley_low', 'valley_high'].map(title => {TITLES}.includes(title))", [True, False])
    search_members(page, "valley_high")
    results.check_value(page, "No area for the filter and the search",
        f"[{CATEGORY}.querySelector('.no-matches').textContent, {GROUPS}.length]", ["No area matches.", 0])
    page.save_screenshot("Filters-without-a-match")
    remove_all(page)
    search_members(page, "Pal 1 of the check")
    results.check_value(page, "Area found by a character that spawns there", TITLES, ["valley_high"])
    page.value(f"{MEMBER_SEARCH}.select()")
    page.press_key("Delete")
    page.wait_for(f"{MEMBER_SEARCH}.value", "")
    check_small_windows(page, results, "areas", LOW_RANGE)


# Checks that each list keeps its layout while its tab is open, also while the user is in another category or tab,
# that another tab has its own, and that no file holds it.
def check_tab(page, results):
    click_value(page, LOW_RANGE)
    page.click_element(PLUS)
    open_randomizer(page, page.click_element)
    page.wait_for(f"{TOOLS} !== null", True)
    results.check_value(page, "No filter in another tab", f"{ACTIVE}.length", 0)
    page.click_element(tab_at(1))
    results.check_value(page, "Filter after another tab", f"{ACTIVE}.length", 1)
    open_group(page, "Overworld Pals", page.click_element, is_open=False)
    page.click_element(reached(page, REVERSE))
    areas = page.value(LAYOUT)
    open_category(page, SPAWNS, page.click_element)
    show_filters(page, False)
    open_group(page, ALPHAS, page.click_element)
    characters = page.value(LAYOUT)
    open_category(page, AREAS, page.click_element)
    results.check_value(page, "Layout of the areas after another category", LAYOUT, areas)
    page.click_element(tab_at(0))
    page.wait_for(f"{CATEGORY} === null", True)
    page.click_element(tab_at(1))
    page.wait_for(f"{CATEGORY} !== null", True)
    results.check_value(page, "Layout of the areas after another tab", LAYOUT, areas)
    open_category(page, SPAWNS, page.click_element)
    results.check_value(page, "Layout of the characters after another category", LAYOUT, characters)
    results.check_value(page, "Names in the saved settings", f"Object.keys(JSON.parse({SAVED})).sort()",
        ["AutoRestore", "ChangedMembers", "Values"])


# Runs the checks of this file on the page of a first visit.
def check_member_filters(page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        load_game(page, results, folder, filters_archive(), SPAWNS)

    page.emulate_focus()
    check_order(page, results)
    check_filter(page, results)
    check_keyboard(page, results)
    check_switches(page, results)
    check_hold(page, results)
    check_marks(page, results)
    check_small_windows(page, results, "characters", "Nocturnal", word("Alpha", "en"))
    check_areas(page, results)
    check_tab(page, results)
