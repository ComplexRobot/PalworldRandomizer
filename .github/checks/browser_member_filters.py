# The checks of the order and the filters of the lists of areas and characters in a real browser, for
# browser_subpath.py: the user chooses an order, and includes and excludes values of the filters by mouse, by finger and
# by keyboard, sees and removes the active filters, and turns all members that show on or off. The tiles show the symbol
# for an alpha and the word for their kind at the same places and as faded as their icons, and small windows show all of
# it.
import json
from enum import StrEnum

from browser_app import IS_VISIBLE, SCROLL_ROOM_OF, TOLERANCE, is_focused
from browser_contrast import COMPUTED_COLOR, TEXT_CONTRAST, contrast_of
from browser_game_data import made_up_folder, start_without_files
from browser_game_note import RANDOMIZER_PLACE, SETUP_PLACE
from browser_key_presses import repeat_until
from browser_member_parts import (GROUPS, LAY_OUT_ALL, LAY_OUT_NEAR, MEMBER_SEARCH, NO_MATCH, OPEN_GROUPS, STATE_OF,
    TILES, TITLE_OF, TITLES, group_of, group_state, load_game, member_tile, press_group, reached, search_members,
    theme_words)
from browser_menu import tab_at
from browser_page import NEXT_DRAWN, PAGE_HEIGHT, PAGE_WIDTH
from browser_pages import SCROLLER
from browser_randomizer_parts import AREAS, CATEGORY, SAVED, SPAWNS, open_category, open_new_randomizer
from browser_randomizer_sizes import OVERLAPS, WIDE_PARTS
from browser_text_size import CUT_TEXTS, LARGE, LARGER_PHONE, STANDARD
from desktop.least_window import LEAST_SIZE
from made_up_game_files import (BOSS_PREFIX, ELEMENT_NAMES, HUMAN, KNOWN_ELEMENTS, NIGHT_PAL, PAL, PAL_ELEMENTS,
    PAL_WORK, SPAWNER, areas_archive, class_of, groups, own_icons, spawn, word)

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

# The lowest and the highest level of each spawn in the areas for the filter of the level. The last area has no level in
# the middle range.
AREA_LEVELS = {"valley_low": [(1, 8)], "valley_high": [(31, 38)], "valley_middle": [(12, 18)],
    "valley_gap": [(3, 7), (31, 38)]}
LOW_RANGE = "1\N{EN DASH}10"
MIDDLE_RANGE = "11\N{EN DASH}20"
HIGH_RANGE = "31\N{EN DASH}40"


# What the user can choose for a value, in the order of the clicks.
class _Choice(StrEnum):
    INCLUDED = "Included"
    EXCLUDED = "Excluded"


# What the page says before the name of an included value, of an excluded one and of one without a choice.
SHOWING = "Showing"
HIDING = "Hiding"
NO_FILTER = "No filter for"

# The value of the filters that only a nocturnal character matches.
NOCTURNAL = "Nocturnal"

# The names of the groups with matches, the title of a Pal that the archive adds by its number, and that of the first.
NORMAL = "Pals"
ALPHAS = "Alpha Pals"
TOWERS = "Tower Bosses"
PREDATORS = "Predators"
PAL_TITLE = "Pal {} of the check"
FIRST_TITLE = PAL_TITLE.format(0)

# The English words for the element types of the usual made-up Pal.
ELEMENT_WORDS = [word(ELEMENT_NAMES[number], "en") for number in PAL_ELEMENTS.values()]

# The tools over the groups, and the parts of them.
TOOLS = f"{CATEGORY}.querySelector('.member-tools')"
ORDER = f"{TOOLS}.querySelector('.select-box')"
REVERSE = f"{TOOLS}.querySelector('.reverse-button')"
FILTERS = f"{TOOLS}.querySelector('.filter-button')"
PANEL = f"{TOOLS}.querySelector('.filter-panel')"
ACTIVE = f"[...{TOOLS}.querySelectorAll('.active-filter')]"
ACTIVE_NAMES = f"{ACTIVE}.map(button => button.ariaLabel.replace('Remove the filter: ', ''))"
REMOVE_ALL = f"{TOOLS}.querySelector('.remove-filters')"

# The tick box for all members that show, or none while nothing filters. And what it shows, with its name, its tooltip,
# its state for a screen reader, the symbol in it and whether it is disabled.
SWITCHES = f"[...{TOOLS}.querySelectorAll('.shown-switch')]"
SWITCH_LOOK = f"""(box => [box.ariaLabel, box.title, box.ariaChecked, box.textContent, box.disabled])({SWITCHES}[0])"""

# How wide the box is and the color in it while all are on, and the same of the tick of a tile that is on.
BOX_LOOKS = f"""[[{SWITCHES}[0].firstChild], [{TILES}.find(tile => {STATE_OF}(tile) === 'on'), '::before']]
    .map(part => getComputedStyle(...part)).map(style => [style.width, style.height, style.backgroundColor])"""

# The function that tells whether a value or an active filter shows a picture before its word, and the number of the
# values that do, by the name of their filter.
HAS_PICTURE = """(button => {
    const word = document.createRange();
    word.selectNode([...button.childNodes].find(part => part.nodeType === Node.TEXT_NODE));
    const picture = button.querySelector('.game-icon > img');
    return picture?.naturalWidth > 0 && picture.getBoundingClientRect().right <= word.getBoundingClientRect().left;
})"""
PICTURED_VALUES = f"""Object.fromEntries([...{PANEL}.querySelectorAll('.filter-values')].map(values =>
    [values.dataset.filter, [...values.querySelectorAll('.filter-value')].filter({HAS_PICTURE}).length])
    .filter(([, count]) => count > 0))"""

# Whether the pictures of the values and of the active filters have a shadow on a light surface.
ARE_SET_OFF = f"""matchMedia('(prefers-color-scheme: light)').matches
    && [...{TOOLS}.querySelectorAll('.game-icon')].every(icon => getComputedStyle(icon).filter !== 'none')"""

# What the page keeps of a list: its open groups, the search, the active filters, the order, whether it is turned around
# and whether the choice of the filters shows.
LAYOUT = f"""[{OPEN_GROUPS}, {MEMBER_SEARCH}.value, {ACTIVE}.map(button => button.ariaLabel), {ORDER}.value,
    {REVERSE}.ariaChecked, {PANEL} !== null]"""

# The titles of the tiles that a filter for nocturnal characters leaves in the group of the usual Pals, and their number
# in all four groups with a match. Those of the bosses of a tower and of the predators lack the first one.
NIGHT_TITLES = [NIGHT_PAL, *(PAL_TITLE.format(number) for number in range(0, MORE_PALS, NIGHT_STEP))]
NIGHT_COUNT = 4 * len(NIGHT_TITLES) - 2

# What tells the choice of each value and of each active filter apart, in the menu first of the two values with a choice
# and then of one without: the symbol, and the colors of symbol, word, frame and surface.
CHOICE_LOOKS = f"""[[...{PANEL}.querySelectorAll('[data-choice]'),
    {PANEL}.querySelector('.filter-value:not([data-choice])')], {ACTIVE}].map(buttons => buttons.map(button => {{
    const mark = button.querySelector('.choice-mark');
    const look = getComputedStyle(button);
    return [mark.innerHTML, [getComputedStyle(mark).color, look.color, look.borderTopColor, look.backgroundColor]];
}}))"""

# The colors of UI/Theme.css for an included value, an excluded one and one without a choice, which has no surface of
# its own.
INCLUDED_COLORS = ("accent-text", "accent-text", "accent", "accent-surface")
EXCLUDED_COLORS = ("excluded-text", "excluded-text", "excluded", "excluded-surface")
OTHER_COLORS = ("text-faint", "text", "line-strong")

# The function that gives red, green and blue of a color from 0 to 255, also of one that a style sheet mixes.
RGB_OF = """(color => {
    const paint = new OffscreenCanvas(1, 1).getContext('2d');
    paint.fillStyle = color;
    paint.fillRect(0, 0, 1, 1);
    return [...paint.getImageData(0, 0, 1, 1).data].slice(0, 3);
})"""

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
SMALL_WINDOWS = (LEAST_SIZE, LARGER_PHONE)


# The archive with Pals that differ in all that a filter looks for, with alphas, predators, bosses of a tower, and with
# areas of several ranges of levels.
def filters_archive():
    names = [f"{PAL}{number}" for number in range(MORE_PALS)]
    pals = {name: {"IsPal": 1, "Rarity": 1 + number % RARITIES, "ZukanIndex": 5 + number,
        "Nocturnal": int(number % NIGHT_STEP == 0), "ElementType1": 1 + number % len(KNOWN_ELEMENTS),
        **{f"WorkSuitability_{kind}": 1 for kind in PAL_WORK if number % 2 == 0}} for number, name in enumerate(names)}
    pals[names[0]] |= PAL_ELEMENTS
    bosses = {f"{start}{name}": {**pals[name], "IsBoss": 1, "ZukanIndex": 0}
        for start in BOSS_STARTS for name in names[::2]}
    areas = {f"Spawner/BP_PalSpawner_Sheets_{name}":
        (class_of(SPAWNER), groups((10, [spawn(pal, levels=levels) for levels in spawns])))
        for pal, (name, spawns) in zip(names, AREA_LEVELS.items(), strict=False)}
    texts = {f"PAL_NAME_{start}{name}": f"{word_before}{PAL_TITLE.format(number)}"
        f"{LONG_NAME if number == LONG_NUMBER else ''}" for start, word_before in {"": "", **BOSS_STARTS}.items()
        for number, name in enumerate(names)}
    return areas_archive(pals | bosses, None, areas, own_icons(names), texts)


# The button for the value with the word among the filters.
def value_box(value):
    return (f"[...{PANEL}.querySelectorAll('.filter-value')]"
        f".find(button => button.lastChild.textContent === {json.dumps(value)})")


# Opens the choice of the filters or closes it.
def show_filters(page, is_shown):
    if page.value(f"{PANEL} !== null") != is_shown:
        page.click_element(reached(page, FILTERS))
        page.wait_for(f"{PANEL} !== null", is_shown)


# Clicks a value without a choice until it has the choice.
def click_value(page, value, choice=_Choice.INCLUDED):
    choices = list(_Choice)

    for reached_choice in choices[:choices.index(choice) + 1]:
        page.click_element(reached(page, value_box(value)))
        page.wait_for(f"{value_box(value)}.dataset.choice", reached_choice)


# Removes all filters by the button for this.
def remove_all(page):
    page.click_element(reached(page, REMOVE_ALL))
    page.wait_for(f"{ACTIVE}.length", 0)


# Gives the page its usual size again, and waits until the tools are wide.
def widen_page(page):
    page.set_size(PAGE_WIDTH, PAGE_HEIGHT)
    page.wait_for(f"{TOOLS}.clientWidth > {PAGE_WIDTH / 2}", True)
    page.value(NEXT_DRAWN)


# Checks the orders that a list offers, and that the list follows the chosen one and its reverse.
def check_order(page, results):
    results.check_value(page, "Orders of the characters", f"[...{ORDER}.options].map(option => option.text)",
        [word("PalpediaNumber", "en"), "Name", "Rarity"])
    press_group(page, NORMAL, page.click_element)
    first = page.value(TITLES)
    page.value(f"{ORDER}.focus()")
    repeat_until(page, f"{ORDER}.value === 'Rarity'", lambda: page.press_key("ArrowDown"))
    results.check_value(page, "Common Pals first", f"{TITLES}[3]", FIRST_TITLE)
    page.click_element(REVERSE)
    results.check_value(page, "Rare Pals first in the reverse order", f"{TITLES}[0]", PAL_TITLE.format(4))
    page.click_element(REVERSE)
    page.value(f"{ORDER}.focus()")
    repeat_until(page, f"{ORDER}.value === 'Palpedia'", lambda: page.press_key("ArrowUp"))
    results.check_value(page, "Pals in the order of the game again", TITLES, first)


# Checks that a filter by the mouse shows only the matches in open groups, that the page names it, and that its removal
# opens the groups as before.
def check_filter(page, results):
    show_filters(page, True)
    results.check_value(page, "Values with a picture before the word", PICTURED_VALUES,
        {"Element": len(KNOWN_ELEMENTS), "Alpha": 1, "Nocturnal": 1, "WorkSuitability": len(PAL_WORK)})
    page.save_screenshot("Filters-of-characters")
    click_value(page, NOCTURNAL)
    results.check_value(page, "Nocturnal characters in open groups",
        f"[{OPEN_GROUPS}, {TITLES}.slice(0, {len(NIGHT_TITLES)})]", [[NORMAL, TOWERS, ALPHAS, PREDATORS], NIGHT_TITLES])
    click_value(page, "3")
    results.check_value(page, "Names of the active filters", ACTIVE_NAMES,
        [f"{SHOWING} {NOCTURNAL}", f"{SHOWING} Rarity 3"])
    results.check_value(page, "Characters that match both filters", TITLES,
        [f"{start}{PAL_TITLE.format(12)}" for start in ("", "Tower ", "", "Wild ")])
    results.check_value(page, "Pictures of the active filters", f"{ACTIVE}.map({HAS_PICTURE})", [True, False])
    page.save_screenshot("Two-filters")
    page.click_element(reached(page, f"{ACTIVE}[0]"))
    results.check_value(page, "One filter left", f"[{ACTIVE}.length, {is_focused(f'{ACTIVE}[0]')}]", [1, True])
    remove_all(page)
    results.check_value(page, "Groups as before the filters", OPEN_GROUPS, [NORMAL])


# Checks that the mouse and a finger take a value from nothing to included, to excluded and back, that the lists follow,
# and that an excluded value hides a Pal which also has an included one.
def check_choices(page, results):
    night = value_box(NOCTURNAL)
    has_night, has_day = (f"{TITLES}.includes({json.dumps(title)})" for title in (FIRST_TITLE, PAL_TITLE.format(1)))

    for way, press in (("the mouse", page.click_element), ("a finger", page.tap_element)):
        place = page.area_of(reached(page, night))

        for start, shows in ((SHOWING, [True, False]), (HIDING, [False, True]), (NO_FILTER, [True, True])):
            press(reached(page, night))
            name = f"{start} {NOCTURNAL}"
            results.check_value(page, f"{name} by {way}", f"[{night}.ariaLabel, {night}.title, {has_night}, {has_day}]",
                [name, name, *shows])
            area = page.area_of(night)
            results.check(f"Value at its place after {name} by {way}", area == place, f"from {place} to {area}")

    first, second = ELEMENT_WORDS
    has_both, has_first = (f"{TITLES}.includes({json.dumps(title)})" for title in (FIRST_TITLE, PAL_TITLE.format(3)))
    click_value(page, first)
    results.check_value(page, "Pals with an included type", f"[{has_both}, {has_first}]", [True, True])
    click_value(page, second, _Choice.EXCLUDED)
    results.check_value(page, "Pal with an included and an excluded type hidden", f"[{has_both}, {has_first}]",
        [False, True])
    results.check_value(page, "Names of an included and an excluded filter", ACTIVE_NAMES,
        [f"{SHOWING} {first}", f"{HIDING} {second}"])
    check_choice_looks(page, results)
    show_filters(page, False)
    results.check_value(page, "Active filters with a closed menu", f"{ACTIVE}.length", 2)
    page.click_element(reached(page, f"{ACTIVE}[1]"))
    results.check_value(page, "Excluded filter removed", f"[{ACTIVE_NAMES}, {has_both}]",
        [[f"{SHOWING} {first}"], True])
    remove_all(page)
    show_filters(page, True)


# The colors of UI/Theme.css as the browser gives them in a computed style.
def theme_colors(page, *names):
    return [page.value(f"{COMPUTED_COLOR}('var(--color-{name})')") for name in names]


# Checks that an included value has the colors of what is chosen, an excluded one its own and one without a choice the
# usual ones, that the text of the first two can be read, also on their other surface under the mouse, that each has a
# symbol of its own, also in a contrast theme, in the colors of the theme, and that the active filters look the same.
def check_choice_looks(page, results):
    page.hover(page.area_of(MEMBER_SEARCH).center)
    values, active = page.value(CHOICE_LOOKS)
    expected = [theme_colors(page, *names) for names in (INCLUDED_COLORS, EXCLUDED_COLORS, OTHER_COLORS)]
    results.check("Colors of the choices", [colors[:len(wanted)] for (_, colors), wanted in
        zip(values, expected, strict=True)] == expected, f"{values}, expected {expected}")
    results.check("Same colors of the active filters", active == values[:-1], f"{active}, expected {values}")

    for place, choice in enumerate(_Choice):
        surfaces = [values[place][1][-1]]
        page.hover(page.area_of(f"{ACTIVE}[{place}]").center)
        surfaces.append(page.value(CHOICE_LOOKS)[1][place][1][-1])
        page.hover(page.area_of(MEMBER_SEARCH).center)
        contrasts = [contrast_of(*(page.value(f"{RGB_OF}({json.dumps(color)})")
            for color in (values[place][1][0], surface))) for surface in surfaces]
        results.check(f"Contrast of a value: {choice}", surfaces[0] != surfaces[1] and min(contrasts) >= TEXT_CONTRAST,
            f"{contrasts} on {surfaces}")

    for has_theme in (False, True):
        page.emulate_contrast_theme(has_theme)
        look = theme_words(has_theme)
        values, active = page.value(CHOICE_LOOKS)
        symbols = [symbol for symbol, _ in values]
        results.check(f"Symbols of the choices {look}", "" not in symbols and len(set(symbols)) == len(symbols)
            and (not has_theme or all(mark == name for _, (mark, name, *_) in values)), f"{values}")
        results.check(f"Same symbols of the active filters {look}", [symbol for symbol, _ in active] == symbols[:-1],
            f"{active}, expected {values}")
        results.check_value(page, f"Tick box covered by the theme {look}",
            f"{SWITCHES}[0].textContent !== '' && getComputedStyle({SWITCHES}[0].firstChild).forcedColorAdjust",
            "none" if has_theme else "auto")
        results.check_value(page, f"Pictures set off from a light surface {look}", ARE_SET_OFF, has_theme)
        page.save_screenshot(f"Choices-{look}")

    page.emulate_contrast_theme(False)


# Checks that the keyboard alone opens the filters, chooses one, turns the matches off and removes the filter.
def check_keyboard(page, results):
    show_filters(page, False)
    page.value(f"{FILTERS}.focus()")
    page.press_key("Enter")
    page.wait_for(f"{PANEL} !== null", True)
    repeat_until(page, is_focused(value_box(NOCTURNAL)), lambda: page.press_key("Tab"))

    for names in ([f"{SHOWING} {NOCTURNAL}"], [f"{HIDING} {NOCTURNAL}"], [], [f"{SHOWING} {NOCTURNAL}"]):
        page.press_key("Space")
        results.check_value(page, f"Active filters after a press of Space: {names}", ACTIVE_NAMES, names)

    repeat_until(page, is_focused(f"{SWITCHES}[0]"), lambda: page.press_key("Tab"))
    page.press_key("Space")
    results.check_value(page, "Matches turned off by the keyboard", f"new Set({TILES}.map({STATE_OF})).size", 1)
    results.check_value(page, "Focus still on the tick box", is_focused(f"{SWITCHES}[0]"), True)
    page.press_key("Space")
    results.check_value(page, "Matches turned on by the keyboard", f"{TILES}.every(tile => {STATE_OF}(tile) === 'on')",
        True)
    page.value(f"{REMOVE_ALL}.focus()")
    page.press_key("Enter")
    results.check_value(page, "Filters removed by the keyboard", f"[{ACTIVE}.length, {is_focused(FILTERS)}]", [0, True])


# Checks in a window as small as a phone, with the open menu, that the page keeps its place when a filter goes, as far
# as it stays long enough. The focus goes to the next active filter, from the last one to that before it, and from the
# only one to the button of the menu.
def check_removal(page, results):
    page.set_size(*LARGER_PHONE)
    show_filters(page, True)

    for name in KNOWN_ELEMENTS[:3]:
        click_value(page, word(name, "en"))

    for removed, focused, left in ((0, f"{ACTIVE}[0]", 2), (1, f"{ACTIVE}[0]", 1), (0, FILTERS, 0)):
        button = reached(page, f"{ACTIVE}[{removed}]")
        down = page.value(f"{SCROLLER}.scrollTop")
        page.click_element(button)
        results.check_value(page, f"Focus with {left} filters left", f"[{ACTIVE}.length, {is_focused(focused)}]",
            [left, True])
        results.check_value(page, f"Place of the page with {left} filters left", f"[{down} > 0, Math.abs("
            f"{SCROLLER}.scrollTop - Math.min({down}, {SCROLL_ROOM_OF}({SCROLLER}))) < {TOLERANCE}]", [True, True])
        page.save_screenshot(f"Removed-filter-{left}-left")

    widen_page(page)


# What the tick box shows with the name, its state and its symbol.
def switch_look(name, state, symbol, is_disabled=False):
    return [name, name, state, symbol, is_disabled]


# Checks that the tick box turns every member that shows off and on, also in a closed group, and no other member, that
# it shows whether all, some or none of them are on, and that it says how many a click changes.
def check_switches(page, results):
    results.check_value(page, "No tick box without a filter", f"{SWITCHES}.length", 0)
    click_value(page, NOCTURNAL)
    tick = page.value(f"{SWITCHES}[0].textContent")
    all_on = switch_look(f"Deselect all shown ({NIGHT_COUNT})", "true", tick)
    results.check_value(page, "Tick box with all on", SWITCH_LOOK, all_on)
    looks = page.value(BOX_LOOKS)
    results.check("Tick box like the tick of a tile", looks[0] == looks[1], f"the sizes and colors: {looks}")
    press_group(page, ALPHAS, page.click_element, is_open=False)
    page.click_element(reached(page, f"{SWITCHES}[0]"))
    results.check_value(page, "Tick box with none on", SWITCH_LOOK,
        switch_look(f"Select all shown ({NIGHT_COUNT})", "false", ""))
    page.save_screenshot("Matches-turned-off")
    night_tile = member_tile(FIRST_TITLE)
    page.click_element(reached(page, night_tile))
    results.check_value(page, "Tick box with one on", f"{SWITCH_LOOK}.toSpliced(3, 1)",
        [f"Select all shown ({NIGHT_COUNT - 1})"] * 2 + ["mixed", False])
    dash = page.value(f"{SWITCH_LOOK}[3]")
    results.check("Tick and dash in the box", tick != dash and "" not in (tick, dash),
        f"the box shows {tick!r} with all on and {dash!r} with one on")
    page.click_element(reached(page, night_tile))
    remove_all(page)
    results.check_value(page, "Groups after the tick box", f"[{group_state(NORMAL)}, {group_state(ALPHAS)}]",
        ["mixed", "mixed"])
    results.check_value(page, "Only the nocturnal Pals off", f"""{TILES}.filter(tile => {STATE_OF}(tile) === 'off')
        .map({TITLE_OF})""", NIGHT_TITLES)
    click_value(page, NOCTURNAL)
    page.click_element(reached(page, f"{SWITCHES}[0]"))
    results.check_value(page, "Tick box with all on again", SWITCH_LOOK, all_on)
    remove_all(page)
    results.check_value(page, "Groups on again", f"[{group_state(NORMAL)}, {group_state(ALPHAS)}]", ["on", "on"])


# Checks that the tiles that the user turns off, together or alone, stay while only the selected ones show, until the
# order changes, and that without the selected ones only those that are off show.
def check_hold(page, results):
    click_value(page, "Selected")
    before = page.value(TITLES)

    for state in ("off", "on"):
        page.click_element(reached(page, f"{SWITCHES}[0]"))
        results.check_value(page, f"All tiles {state} at their places",
            f"[{TITLES}, [...new Set({TILES}.map({STATE_OF}))]]", [before, [state]])

    page.click_element(reached(page, member_tile(FIRST_TITLE)))
    results.check_value(page, "Tile that was turned off at its place",
        f"[{TITLES}, {STATE_OF}({member_tile(FIRST_TITLE)})]", [before, "off"])
    page.click_element(reached(page, REVERSE))
    results.check_value(page, "Tile gone after another order", f"{TILES}.length", len(before) - 1)
    page.click_element(REVERSE)
    page.click_element(reached(page, value_box("Selected")))
    results.check_value(page, "Only the members that are not selected", TITLES, [FIRST_TITLE, HUMAN])
    remove_all(page)
    page.click_element(reached(page, member_tile(FIRST_TITLE)))
    page.wait_for(group_state(NORMAL), "on")


# Checks the symbol for an alpha and the words for the kinds on tiles that are on and on those that are off, in the
# usual look and in a contrast theme.
def check_marks(page, results):
    groups_with_marks = (PREDATORS, ALPHAS, TOWERS)

    for label in groups_with_marks:
        press_group(page, label, page.click_element)

    reached(page, group_of(ALPHAS))
    page.click_element(reached(page, f"{TILES}.find(tile => tile.querySelector('.kind-word') !== null)"))
    alpha = word("Alpha", "en")
    page.wait_for(f"{MARKS}.every(([, , , hasPicture]) => hasPicture)", True)
    marks = page.value(MARKS)
    results.check("Symbols for an alpha", {tuple(mark[2:]) for mark in marks}
        == {(MARK_HEIGHT, True, "1", alpha), (MARK_HEIGHT, True, "0.5", alpha)} and len({tuple(mark[:2])
        for mark in marks}) == 1, f"the places, heights, pictures, strengths and tooltips: {marks}")
    results.check_value(page, "Nothing under the symbol for an alpha", COVERED_MARKS, [])
    results.check_value(page, "Words for the kinds", KIND_WORDS, [word("TowerBoss", "en"), word("Predator", "en")])
    colors = page.value(WORD_COLORS)
    results.check("Words for the kinds fainter while off", colors[0] != colors[1], f"the colors on and off: {colors}")
    results.check_value(page, "Words for the kinds at one height in each line", UNEVEN_LINES, 0)
    name = ", ".join([FIRST_TITLE, f"{BOSS_PREFIX}{PAL}0", alpha, *ELEMENT_WORDS])
    results.check_value(page, "Name of an alpha for a screen reader",
        f"{TILES}.some(tile => tile.ariaLabel === {json.dumps(name)})", True)

    for has_theme in (False, True):
        page.emulate_contrast_theme(has_theme)
        look = theme_words(has_theme)
        results.check_value(page, f"Symbol and word visible {look}",
            f"[...{CATEGORY}.querySelectorAll('.alpha-mark img, .kind-word')].every({IS_VISIBLE})", True)
        results.check_value(page, f"No word lost {look}", HAS_LOST_WORDS, False)
        page.save_screenshot(f"Marks-{look}")

    page.emulate_contrast_theme(False)

    for label in groups_with_marks:
        press_group(page, label, page.click_element, is_open=False)


# Checks that small windows with text of the usual and of double size show the filters whole, with the first value
# included and the second one excluded.
def check_small_windows(page, results, title, *values):
    show_filters(page, True)

    for value, choice in zip(values, _Choice, strict=False):
        click_value(page, value, choice)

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
    widen_page(page)


# Checks that a range of the filter for the level shows and hides just the areas that have a level in it, and no area
# whose levels lie below and above it.
def check_levels(page, results):
    shown_areas = f"{json.dumps(list(AREA_LEVELS))}.filter(title => {TITLES}.includes(title))"

    for levels, included, others in ((LOW_RANGE, ["valley_low", "valley_gap"], ["valley_high", "valley_middle"]),
            (MIDDLE_RANGE, ["valley_middle"], ["valley_low", "valley_high", "valley_gap"]),
            (HIGH_RANGE, ["valley_high", "valley_gap"], ["valley_low", "valley_middle"])):
        click_value(page, levels)
        results.check_value(page, f"Areas with the levels {levels}", shown_areas, included)
        page.click_element(reached(page, value_box(levels)))
        results.check_value(page, f"Areas without the levels {levels}", shown_areas, others)
        remove_all(page)


# Checks the order, a filter and the search of the areas, which finds one by a character that spawns there.
def check_areas(page, results):
    open_category(page, AREAS, page.click_element)
    results.check_value(page, "Orders of the areas", f"[...{ORDER}.options].map(option => option.text)",
        ["Name", "Lowest level"])
    results.check_value(page, "Areas without the filters of the characters", f"{ACTIVE}.length", 0)
    show_filters(page, True)
    page.save_screenshot("Filters-of-areas")
    check_levels(page, results)
    click_value(page, LOW_RANGE)
    search_members(page, "valley_high")
    results.check_value(page, "No area for the filter and the search",
        f"[{NO_MATCH}, {GROUPS}.length]", ["No area matches.", 0])
    results.check_value(page, "Tick box without a match", SWITCH_LOOK,
        switch_look("Select all shown (0)", "false", "", is_disabled=True))
    page.save_screenshot("Filters-without-a-match")
    remove_all(page)
    search_members(page, PAL_TITLE.format(1))
    results.check_value(page, "Area found by a character that spawns there", TITLES, ["valley_high"])
    page.value(f"{MEMBER_SEARCH}.select()")
    page.press_key("Delete")
    page.wait_for(f"{MEMBER_SEARCH}.value", "")
    check_small_windows(page, results, "areas", LOW_RANGE)


# Checks that each list keeps its layout while its tab is open, also while the user is in another category or tab,
# that another tab has its own, and that no file holds it.
def check_tab(page, results):
    click_value(page, LOW_RANGE)
    click_value(page, HIGH_RANGE, _Choice.EXCLUDED)
    open_new_randomizer(page)
    page.wait_for(f"{TOOLS} !== null", True)
    results.check_value(page, "No filter in another tab", f"{ACTIVE}.length", 0)
    page.click_element(tab_at(RANDOMIZER_PLACE))
    results.check_value(page, "Filters after another tab", ACTIVE_NAMES,
        [f"{SHOWING} Level {LOW_RANGE}", f"{HIDING} Level {HIGH_RANGE}"])
    press_group(page, "Overworld Pals", page.click_element, is_open=False)
    page.click_element(reached(page, REVERSE))
    areas = page.value(LAYOUT)
    open_category(page, SPAWNS, page.click_element)
    show_filters(page, False)
    press_group(page, ALPHAS, page.click_element)
    search_members(page, FIRST_TITLE)
    page.wait_for(f"{TITLES}.every(title => title.endsWith({json.dumps(FIRST_TITLE)}))", True)
    characters = page.value(LAYOUT)
    open_category(page, AREAS, page.click_element)
    results.check_value(page, "Layout of the areas after another category", LAYOUT, areas)
    page.click_element(tab_at(SETUP_PLACE))
    page.wait_for(f"{CATEGORY} === null", True)
    page.click_element(tab_at(RANDOMIZER_PLACE))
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
    check_choices(page, results)
    check_keyboard(page, results)
    check_removal(page, results)
    check_switches(page, results)
    check_hold(page, results)
    check_marks(page, results)
    check_small_windows(page, results, "characters", NOCTURNAL, word("Alpha", "en"))
    check_areas(page, results)
    check_tab(page, results)
