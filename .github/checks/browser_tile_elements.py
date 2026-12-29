# The checks of the symbols of the element types on the tiles of the characters in a real browser, for
# browser_subpath.py: they lie over the lower right corner of the icon, each with its word and a shadow, and keep
# their colors on a tile that is off. They are gray on a disabled one, and in a contrast theme also on one that is off.
# A character without a type has none, and nothing moves when they arrive.
from browser_game_data import made_up_folder, start_without_files
from browser_member_filters import FIRST_TITLE, LONG_NAME, LONG_NUMBER, MORE_PALS, NORMAL, filters_archive
from browser_member_parts import (LAY_OUT_ALL, LAY_OUT_NEAR, STATE_OF, TILES, load_game, member_tile, open_group,
    reached)
from browser_page import PAGE_HEIGHT, PAGE_WIDTH
from browser_randomizer_parts import SPAWNS
from browser_randomizer_sizes import OVERLAPS, WIDE_PARTS
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from made_up_game_files import ELEMENT_NAMES, KNOWN_ELEMENTS, PAL_ELEMENTS, word

# The title of each tile with symbols, and their tooltips. The words also end what the tile says.
SYMBOLS = f"""{TILES}.map(tile => [tile.querySelector('.member-title').textContent,
    [...tile.querySelectorAll('.element-mark')].map(mark => mark.title)]).filter(([, words]) => words.length > 0)"""
UNSAID_WORDS = f"""{TILES}.filter(tile => !tile.ariaLabel.endsWith(
    [...tile.querySelectorAll('.element-mark')].map(mark => mark.title).join(', '))).map(tile => tile.ariaLabel)"""

# The places of the symbols of the tiles, each once: the width and the height of each, how far they stick out of the
# icon to the right and at the bottom, and how far each one after the first lies over the one before.
PLACES = f"""[...new Set({TILES}.filter(tile => tile.querySelector('.element-mark') !== null).map(tile => {{
    const icon = tile.querySelector('.member-icon').getBoundingClientRect();
    const marks = [...tile.querySelectorAll('.element-mark')].map(mark => mark.getBoundingClientRect());
    return JSON.stringify([marks.map(mark => [mark.width, mark.height, mark.bottom - icon.bottom].map(Math.round)),
        Math.round(marks.at(-1).right - icon.right),
        marks.slice(1).map((mark, place) => Math.round(marks[place].right - mark.left))]);
}}))].map(JSON.parse)"""
ONE_PLACE = [18, 18, 3]
RIGHT = 5
OVERLAP = 9

# The function that tells whether the first symbol of a tile lies on top where the second one overlaps it.
IS_FIRST_ON_TOP = """(tile => {
    const marks = [...tile.querySelectorAll('.element-mark')];
    const [first, second] = marks.map(mark => mark.getBoundingClientRect());
    return document.elementFromPoint((second.left + first.right) / 2, (first.top + first.bottom) / 2)
        .closest('.element-mark') === marks[0];
})"""

# The function that gives the look of the first symbol of a tile as it is and once the tile is disabled: whether it has
# a shadow, how gray it is, and its strength.
LOOKS_OF = """(tile => [false, true].map(isDisabled => {
    tile.disabled = isDisabled;
    const { filter, opacity } = getComputedStyle(tile.querySelector('.element-mark > .game-icon'));
    const look = [filter.includes('drop-shadow'), filter.match(/grayscale\\(.*?\\)/)?.[0] ?? null, opacity];
    tile.disabled = false;
    return look;
}))"""
WHOLE_LOOK = [True, None, "1"]
DIMMED_LOOK = [True, None, "0.65"]
GRAY_LOOK = [True, "grayscale(1)", "0.6"]

# The last tile with a type, whether it has the picture of a symbol, and its height with the place of the name in it.
LAST_TILE = member_tile(f"Pal {MORE_PALS - 1} of the check")
HAS_PICTURE = f"({LAST_TILE}.querySelector('.element-mark img')?.naturalWidth > 0)"
HEIGHTS = f"""(tile => [tile, tile.querySelector('.member-title')].map(part => part.getBoundingClientRect())
    .reduce((outer, inner) => [outer.height, inner.top - outer.top]))({LAST_TILE})"""

# The small windows in CSS pixels, of which the first shows only a few tiles at once.
SMALL_WINDOWS = ((390, 360), (390, 844))


# The tooltips of the symbols of each Pal that the archive adds, by its title. The first one has the types of the usual
# made-up Pal, and each other one a single type.
def expected_symbols():
    first = [word(ELEMENT_NAMES[place], "en") for place in PAL_ELEMENTS.values()]
    others = [[f"Pal {number} of the check{LONG_NAME if number == LONG_NUMBER else ''}",
        [word(KNOWN_ELEMENTS[number % len(KNOWN_ELEMENTS)], "en")]] for number in range(1, MORE_PALS)]
    return [[FIRST_TITLE, first], *others]


# Checks which tiles have symbols, their words and their places. All tiles are near the view.
def check_symbols(page, results):
    page.value(LAY_OUT_ALL)
    results.check_value(page, "Symbols of the element types", SYMBOLS, expected_symbols())
    results.check_value(page, "Element types that a screen reader does not hear", UNSAID_WORDS, [])
    results.check_value(page, "Places of the symbols", PLACES,
        [[[ONE_PLACE] * 2, RIGHT, [OVERLAP]], [[ONE_PLACE], RIGHT, []]])
    page.value(LAY_OUT_NEAR)


# Checks that the symbols keep their colors on a tile that is off, where they are only dimmed, and are gray on a
# disabled one. In a contrast theme they are gray on both.
def check_looks(page, results):
    tile = member_tile(FIRST_TITLE)
    reached(page, tile)
    page.wait_for(f"{tile}.querySelectorAll('.element-mark img').length", len(PAL_ELEMENTS))
    results.check_value(page, "First symbol on top of the second", f"{IS_FIRST_ON_TOP}({tile})", True)

    for state, *looks in (("on", WHOLE_LOOK, WHOLE_LOOK), ("off", DIMMED_LOOK, GRAY_LOOK)):
        for has_theme, look in zip((False, True), looks, strict=True):
            page.emulate_contrast_theme(has_theme)
            theme = "in a contrast theme" if has_theme else "in the usual look"
            results.check_value(page, f"Symbols on a tile that is {state} {theme}",
                f"[{STATE_OF}({tile}), {LOOKS_OF}({tile})]", [state, [look, GRAY_LOOK]])
            page.save_screenshot(f"Elements-{state}-{'contrast' if has_theme else 'usual'}")

        page.emulate_contrast_theme(False)
        page.click_element(reached(page, tile))


# Checks in a small window that a tile out of sight has no picture of a symbol and gets it without a change of its
# height or of the place of its name, and that small windows with text of double size show each tile whole.
def check_small_windows(page, results):
    for place, size in enumerate(SMALL_WINDOWS):
        page.set_size(*size)
        page.value(LAY_OUT_ALL)

        if place == 0:
            check_arrival(page, results)

        for pixels in (STANDARD, LARGE):
            page.set_text_size(pixels)
            results.check_value(page, f"Tiles with symbols whole in a window of {size} with text of {pixels} pixels",
                f"[{WIDE_PARTS}, {CUT_TEXTS}, {OVERLAPS}]", [[], [], []])
            page.save_screenshot(f"Elements-{size[1]}-{pixels}")

        page.set_text_size(STANDARD)

    page.value(LAY_OUT_NEAR)
    page.set_size(PAGE_WIDTH, PAGE_HEIGHT)


# Checks what the arrival of the pictures changes on the last tile, which is out of sight at first.
def check_arrival(page, results):
    page.value(f"{TILES}[0].scrollIntoView()")
    results.check_value(page, "No picture of a symbol out of sight", HAS_PICTURE, False)
    before = page.value(HEIGHTS)
    reached(page, LAST_TILE)
    results.check_value(page, "Picture of a symbol in sight", HAS_PICTURE, True)
    results.check_value(page, "Tile as high as before its pictures", HEIGHTS, before)


# Runs the checks of this file on the page of a first visit.
def check_tile_elements(page, results):
    start_without_files(page)

    with made_up_folder() as folder:
        load_game(page, results, folder, filters_archive(), SPAWNS)

    page.emulate_focus()
    open_group(page, NORMAL, page.click_element)
    check_symbols(page, results)
    check_looks(page, results)
    check_small_windows(page, results)
