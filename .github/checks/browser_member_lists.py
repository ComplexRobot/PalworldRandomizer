# The checks of the groups of areas and characters on the Randomizer Settings page in a real browser, for
# browser_subpath.py: the note without the game files, and with the made-up ones the tiles of the members, the
# switches of groups and the tiles by mouse and finger, the search, the warning, the names in two languages, the icons,
# the looks of each state of a switch and of a tile, small windows, and the choices after a reload.
import json

from browser_app import APP_RING, IS_VISIBLE, PLUS, SHOWN_PAGE, is_focused, restarts
from browser_category_parts import CATEGORIES, categories_with
from browser_game_data import made_up_folder, start_without_files
from browser_language_list import choose_second_language
from browser_member_parts import (CLEAR_BUTTON, GROUPS, LAY_OUT_ALL, LAY_OUT_NEAR, MEMBER_SEARCH, OPEN_GROUPS,
    STATE_OF, TILES, TITLES, group_of, group_state, load_game, member_tile, open_group, search_members)
from browser_page import PAGE_HEIGHT, PAGE_WIDTH, shown
from browser_pages import drawn_fonts
from browser_randomizer_parts import AREAS, CATEGORY, SAVED, SPAWNS, control_of, open_category, open_randomizer
from browser_randomizer_sizes import OVERLAPS, WIDE_PARTS
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from cases.category_cases import SETUP
from made_up_game_files import NAMES, PAL, groups_archive, word

# The groups that the checks open, and their members in the made-up archive.
OVERWORLD = "Overworld Pals"
NORMAL = "Pals"
ALPHAS = "Alpha Pals"
ADDITIONAL_SYMBOLS = "Additional Symbols"
FIELDS = ["green_A", "plain"]

# The names of the first Pal in English and in European Spanish, the second language of the list, and the code of that
# one.
ENGLISH, SPANISH = (NAMES[folder][0] for folder in ("en", "es"))
SPANISH_CODE = "es-ES"

# The name of Japanese in the list, whose letters a font of the app holds, and the selector of the names of the members.
JAPANESE = "日本語"
NAME_SELECTOR = ".member-title"

# The note that shows without the game files, its button and whether the warning about the symbols shows.
NOTE = f"{CATEGORY}.querySelector('.game-note')"
SETUP_BUTTON = f"{NOTE}.querySelector('button')"
WARNING = f"{group_of(ADDITIONAL_SYMBOLS)}.querySelector('.warning-block')"
SHOWS_WARNING = f"{WARNING}.innerText.includes('Many of these symbols do not work')"

# What the page says when a search finds nothing.
NO_MATCH = f"{CATEGORY}.querySelector('.no-matches').textContent"

# The title, the symbol and the word for an alpha of each tile that shows, null for each that it lacks, and the
# language.
TILE_TEXTS = f"""{TILES}.map(tile => [...['.member-title', '.member-symbol']
    .map(part => tile.querySelector(part)?.textContent ?? null), tile.querySelector('.alpha-mark')?.title ?? null,
    tile.querySelector('.member-title').lang])"""

# The function that tells whether the tile has the picture of an icon, and the width and the height of each place of an
# icon.
HAS_PICTURE = "(tile => tile.querySelector('.member-icon img')?.naturalWidth > 0)"
ICON_SIZES = f"""{TILES}.map(tile => tile.querySelector('.member-icon').getBoundingClientRect())
    .map(({{ width, height }}) => [width, height])"""
ICON_SIZE = 44

# The changed members that the browser keeps.
SAVED_MEMBERS = f"JSON.parse({SAVED})?.ChangedMembers"

# The look of the switch of each group: its state, the place of its thumb, and the width and the height of the thumb.
SHAPES = f"""{GROUPS}.map(group => group.querySelector('.switch')).map(control => {{
    const thumb = getComputedStyle(control, '::before');
    return [{STATE_OF}(control), getComputedStyle(control).justifyContent, thumb.width, thumb.height];
}})"""

# The look of the first tile that is on and the first one that is off: whether the tick shows on its box, which no color
# behind the symbol covers in a contrast theme, and how much color, light and strength the icon has.
TILE_LOOKS = f"""['on', 'off'].map(state => {TILES}.find(tile => {STATE_OF}(tile) === state)).map(tile => {{
    const [box, tick] = ['::before', '::after'].map(part => getComputedStyle(tile, part));
    const {{ filter, opacity }} = getComputedStyle(tile.querySelector('.game-icon'));
    const isCovered = matchMedia('(forced-colors: active)').matches && tick.forcedColorAdjust !== 'none';
    return [tick.content !== 'none' && tick.color !== box.backgroundColor && !isCovered, filter, opacity];
}})"""
WHOLE_ICON = ["none", "1"]

# The same of the icon of a tile that is off and of that of a disabled tile, in the usual look, and of both in a
# contrast theme.
FADED_ICON = ["grayscale(0.5) brightness(1.2)", "0.5"]
DISABLED_ICON = ["grayscale(1) brightness(1.4)", "0.6"]
GRAY_ICON = ["grayscale(1)", "0.6"]

# How much color, light and strength the icon of the same two tiles has while each is disabled.
DISABLED_LOOKS = f"""['on', 'off'].map(state => {TILES}.find(tile => {STATE_OF}(tile) === state)).map(tile => {{
    tile.disabled = true;
    const {{ filter, opacity }} = getComputedStyle(tile.querySelector('.game-icon'));
    const look = [filter, opacity];
    tile.disabled = false;
    return look;
}})"""

# Whether the place of the second tile, which cuts off all around it, has the room for the ring of the focus.
HAS_RING_ROOM = f"""(tile => {{
    const {{ outlineWidth, outlineOffset }} = getComputedStyle(tile);
    const [inner, outer] = [tile, tile.parentElement].map(part => part.getBoundingClientRect());
    const ring = Number.parseFloat(outlineWidth) + Number.parseFloat(outlineOffset);
    return Math.min(inner.left - outer.left, inner.top - outer.top, outer.right - inner.right,
        outer.bottom - inner.bottom) >= ring;
}})({TILES}[1])"""

# The small windows in CSS pixels.
SMALL_WINDOWS = ((480, 360), (320, 480), (390, 844))


# Checks that the note of each category leads to Setup while no game is loaded, and that a switch of a group works.
def check_without_game(page, results):
    start_without_files(page)

    for title in (AREAS, SPAWNS):
        open_new_randomizer(page)
        open_category(page, title, page.click_element)
        results.check_value(page, f"Note of {title} without the game files", f"{IS_VISIBLE}({NOTE})", True)
        results.check_value(page, f"No button of a group of {title}",
            f"{CATEGORY}.querySelectorAll('.group-button, .member-tools').length", 0)
        page.save_screenshot(f"Members-{title}-without-game")
        page.click_element(SETUP_BUTTON)
        results.check_value(page, f"Setup opened from the note of {title}", CATEGORIES, categories_with(SETUP))


# Opens the Randomizer Settings page in a new tab.
def open_new_randomizer(page):
    page.click_element(PLUS)
    open_randomizer(page, page.click_element)


# Checks that a click on a member changes and saves it alone, that its group is then mixed and a click turns this on,
# that opening changes no switch, and that a click on the last member that is on turns its group off.
def check_choices(page, results, way, press):
    results.check_value(page, f"Closed groups at first by {way}", OPEN_GROUPS, [])
    open_group(page, OVERWORLD, press)
    results.check_value(page, f"Areas of a group opened by {way}", TITLES, FIELDS)
    results.check_value(page, f"Group after it opened by {way}", group_state(OVERWORLD), "on")
    press(shown(page, member_tile(FIELDS[1])))
    results.check_value(page, f"Mixed group after a member turned off by {way}",
        f"[{group_state(OVERWORLD)}, ...{TILES}.map({STATE_OF})]", ["mixed", "on", "off"])
    results.check_value(page, f"Member saved by {way}", f"Object.keys({SAVED_MEMBERS})", ["RandomizeField"])
    press(shown(page, control_of(OVERWORLD)))
    results.check_value(page, f"Mixed group turned on by {way}",
        f"[{group_state(OVERWORLD)}, ...{TILES}.map({STATE_OF})]", ["on", "on", "on"])
    results.check_value(page, f"No changed member of a group that is on, by {way}", SAVED_MEMBERS, {})

    for title in FIELDS:
        press(shown(page, member_tile(title)))

    results.check_value(page, f"Group off with its last member, by {way}", group_state(OVERWORLD), "off")
    press(shown(page, control_of(OVERWORLD)))
    results.check_value(page, f"Group turned on by {way}", group_state(OVERWORLD), "on")
    open_group(page, OVERWORLD, press, is_open=False)
    results.check_value(page, f"Group after it closed by {way}", f"[{group_state(OVERWORLD)}, {TITLES}.length]",
        ["on", 0])


# Checks the tiles of characters: the name with its language, the symbol, the mark of an alpha, and an icon of one size.
def check_tiles(page, results):
    open_category(page, SPAWNS, page.click_element)

    for label in (NORMAL, ALPHAS):
        open_group(page, label, page.click_element)
        shown(page, group_of(label))
        results.check_value(page, f"Picture in each tile of {label}",
            f"[...{group_of(label)}.querySelectorAll('.member-tile')].every({HAS_PICTURE})", True)

    results.check_value(page, "Tile of a Pal with a name", f"{TILE_TEXTS}[0]", [ENGLISH, PAL, None, "en"])
    results.check_value(page, "Tile of an alpha",
        f"{TILE_TEXTS}.find(texts => texts.includes('BOSS_{PAL}'))?.[2]", word("Alpha", "en"))
    results.check_value(page, "Tile of a Pal without a name",
        f"{TILE_TEXTS}.some(([, symbol,, language]) => symbol === null && language === '')", True)
    results.check_value(page, "Size of each icon", ICON_SIZES, [[ICON_SIZE] * 2] * page.value(f"{TILES}.length"))
    page.save_screenshot("Members-of-two-groups")


# Checks that the browser draws a Japanese name in a font of the system, because the app has only some of the letters.
def check_system_font(page, results):
    text = f"{TILES}[0].querySelector('{NAME_SELECTOR}').firstChild.data"
    page.value(f"{text} = {json.dumps(JAPANESE)}")
    fonts, *_ = drawn_fonts(page, NAME_SELECTOR)
    results.check("Japanese name in fonts of the system", len(fonts) > 0 and not any(is_own for _, is_own in fonts),
        f"the fonts and whether the app brought them: {fonts}")
    page.value(f"{text} = {json.dumps(ENGLISH)}")


# Checks that the warning shows while its group is closed and open, and that the switch of the group names it.
def check_warning(page, results):
    results.check_value(page, "Warning over a closed group", SHOWS_WARNING, True)
    open_group(page, ADDITIONAL_SYMBOLS, page.click_element)
    results.check_value(page, "Warning over an open group", SHOWS_WARNING, True)
    results.check_value(page, "Warning in the description of the switch",
        f"document.getElementById({control_of(ADDITIONAL_SYMBOLS)}.getAttribute('aria-describedby').split(' ')[1])"
        f".contains({WARNING})", True)
    shown(page, group_of(ADDITIONAL_SYMBOLS))
    page.save_screenshot("Members-with-warning")
    open_group(page, ADDITIONAL_SYMBOLS, page.click_element, is_open=False)


# Checks a search by a symbol and one by a name, one that finds nothing, and the button that empties the box, after
# which the groups are open as before.
def check_search(page, results):
    opened = page.value(OPEN_GROUPS)
    shown(page, MEMBER_SEARCH)
    page.click_element(MEMBER_SEARCH)
    search_members(page, "predator_")
    results.check_value(page, "Members found by their symbols", f"{TILES}.length === 2 && {OPEN_GROUPS}.length", 2)
    page.save_screenshot("Members-found")
    page.click_element(shown(page, control_of(ADDITIONAL_SYMBOLS)))
    results.check_value(page, "Whole group turned on during a search",
        f"[{group_state(ADDITIONAL_SYMBOLS)}, {SAVED_MEMBERS}]", ["on", {}])
    page.click_element(shown(page, control_of(ADDITIONAL_SYMBOLS)))
    shown(page, MEMBER_SEARCH)
    search_members(page, ENGLISH.upper())
    results.check_value(page, "Members found by a name", f"{TITLES}.includes({json.dumps(ENGLISH)})", True)
    search_members(page, "nothing of this name")
    results.check_value(page, "Search without a match", f"[{NO_MATCH}, {GROUPS}.length]",
        ["No character matches.", 0])
    page.click_element(CLEAR_BUTTON)
    results.check_value(page, "Groups after a search", f"[{NO_MATCH}, {OPEN_GROUPS}]", ["", opened])
    results.check_value(page, "Focus on the emptied search box", is_focused(MEMBER_SEARCH), True)


# Checks that the shape of a switch tells on, mixed and off apart, and the tick and the icon of a tile on and off, in
# the usual look and in a contrast theme. The icon of a disabled tile is all gray, in a contrast theme also that of one
# that is off.
def check_shapes(page, results):
    page.emulate_focus()
    page.click_element(shown(page, member_tile(ENGLISH)))
    page.wait_for(group_state(NORMAL), "mixed")

    for has_theme in (False, True):
        look = "in a contrast theme" if has_theme else "in the usual look"
        page.emulate_contrast_theme(has_theme)
        faded, disabled = (GRAY_ICON, GRAY_ICON) if has_theme else (FADED_ICON, DISABLED_ICON)
        shapes = {state: tuple(shape) for state, *shape in page.value(SHAPES)}
        results.check(f"Shapes of the states {look}", len(shapes) == 3 and len(set(shapes.values())) == 3,
            f"the shapes {shapes}")
        results.check_value(page, f"Tick and icon of a tile that is on and of one that is off {look}", TILE_LOOKS,
            [[True, *WHOLE_ICON], [False, *faded]])
        results.check_value(page, f"Icons of disabled tiles {look}", DISABLED_LOOKS, [disabled] * 2)
        page.value(f"{TILES}[1].focus({{ focusVisible: true }})")
        results.check_value(page, f"Ring of the focus around a tile {look}",
            f"getComputedStyle({TILES}[1]).outlineStyle", APP_RING)
        results.check_value(page, f"Room for the ring around a tile {look}", HAS_RING_ROOM, True)
        page.save_screenshot(f"Members-mixed-{look.replace(' ', '-')}")

    page.emulate_contrast_theme(False)


# Checks that in small windows with text of the usual and of double size nothing is wider than the page, cut or over
# another text, with open and closed groups.
def check_small_windows(page, results):
    page.value(LAY_OUT_ALL)

    for size in SMALL_WINDOWS:
        page.set_size(*size)

        for pixels in (STANDARD, LARGE):
            page.set_text_size(pixels)
            state = f"in a window of {size} with text of {pixels} pixels"
            results.check_value(page, f"Lists whole {state}", f"[{WIDE_PARTS}, {CUT_TEXTS}, {OVERLAPS}]", [[], [], []])
            shown(page, group_of(ALPHAS))
            page.save_screenshot(f"Members-{size[0]}-{pixels}")

    page.value(LAY_OUT_NEAR)
    page.set_text_size(STANDARD)
    page.set_size(PAGE_WIDTH, PAGE_HEIGHT)


# Checks that the names follow the language of the app, and that a reload brings back the choices, the language and,
# once the remembered files are loaded, the lists.
def check_next_visit(page, results):
    choose_second_language(page)
    results.check_value(page, "Name in the second language", f"{TILE_TEXTS}[0]", [SPANISH, PAL, None, SPANISH_CODE])
    results.check("App with a game after a reload", restarts(page), "the app started again")
    page.click_element(f"{SHOWN_PAGE}.querySelectorAll('.page-button')[0]")
    results.check_value(page, "Saved member after a reload", SAVED_MEMBERS, {"SpawnPals": [PAL]})
    page.wait_for(f"{MEMBER_SEARCH} !== null", True)
    page.click_element(f"{SHOWN_PAGE}.querySelectorAll('.category')[4]")
    group = f"{GROUPS}[0]"
    page.click_element(f"{group}.querySelector('.group-button')")
    results.check_value(page, "Group and members after a reload",
        f"[{STATE_OF}({group}.querySelector('.switch')), {STATE_OF}({TILES}[0]), {TITLES}[0]]",
        ["mixed", "off", SPANISH])


# Runs the checks of this file on the page of a first visit.
def check_member_lists(page, results):
    check_without_game(page, results)

    with made_up_folder() as folder:
        load_game(page, results, folder, groups_archive(), AREAS)
        check_choices(page, results, "mouse", page.click_element)
        check_choices(page, results, "finger", page.tap_element)
        check_tiles(page, results)
        check_system_font(page, results)
        check_warning(page, results)
        check_search(page, results)
        check_shapes(page, results)
        check_small_windows(page, results)
        check_next_visit(page, results)
