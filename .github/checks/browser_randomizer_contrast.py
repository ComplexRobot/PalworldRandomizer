# The checks of the Randomizer Settings page in a contrast theme, in a real browser, for browser_subpath.py. The
# switches, the options, the bars of the rarity weights and the disabled rows show their state in the colors of the
# theme, and the symbols of the cut descriptions stand out from the page. An open description has the color of its row,
# and shows nothing of its button but the ring of the focus.
from itertools import product

from browser_app import TEXTS_OF, start_with_focus
from browser_contrast import COMPUTED_COLOR
from browser_long_descriptions import DISABLED_ROW, NO_REST, REST_OF
from browser_page import shown
from browser_randomizer_keyboard import RING, look_faults
from browser_randomizer_looks import (BAR_COUNT, IS_DISABLED, OPTION, SHOWN_COLOR, SWITCH, TRANSPARENT, bars_of,
    states_of, texts_of)
from browser_randomizer_parts import (AREA_GROUPS, CATEGORY, LEVELS, PROBABILITY, SPAWN_GROUPS, SYMBOL_SELECTOR,
    button_of, description_of, disable_most, open_category, open_randomizer, press_enter_in_description)
from cases.randomizer_cases import SCALE_MODE

# The colors of a contrast theme: those of texts and controls, of what is chosen, of what is disabled and of the page.
GRAY = "GrayText"
HIGHLIGHT = "Highlight"
PAGE_TEXT = "CanvasText"
THEME_COLORS = ("Canvas", PAGE_TEXT, "ButtonFace", "ButtonText", "Field", "FieldText", HIGHLIGHT, "HighlightText",
    GRAY)

# The red, green and blue that each of them shows on the page.
PALETTE = f"{[*THEME_COLORS]}.map({COMPUTED_COLOR}).map(color => {SHOWN_COLOR}(color, {CATEGORY}))"

# Whether each symbol of a cut description of the category is on a disabled row, and the colors of the line around it
# and of the page.
SYMBOL_LOOKS = f"""[...{CATEGORY}.querySelectorAll('{SYMBOL_SELECTOR}')].map(symbol => [{IS_DISABLED}(symbol),
    ...[getComputedStyle(symbol).borderTopColor, '{TRANSPARENT}']
        .map(color => {SHOWN_COLOR}(color, symbol.parentElement))])"""

# The categories whose looks the checks read. Together they have a switch and an option of each state.
LOOKED_AT_CATEGORIES = (AREA_GROUPS, SPAWN_GROUPS, PROBABILITY, LEVELS)


# The looks in each category that the function reads on the page.
def looks_in_categories(page, looks_of):
    looks = []

    for title in LOOKED_AT_CATEGORIES:
        open_category(page, title, page.click_element)
        looks += looks_of(page)

    return looks


# Checks that each text has the gray of the theme when it is disabled and only then. A cut description opens
# on a disabled row too, so its symbol never has the gray.
def check_texts(results, state, looks, palette):
    wrong = [look for look in looks
        if (look.color == palette[GRAY]) != (look.is_disabled and not look.is_symbol)
        or look.color not in palette.values()]
    results.check(f"Gray of the disabled texts in a contrast theme {state}",
        not wrong and {(look.is_disabled, look.is_symbol) for look in looks} == {*product((True, False), repeat=2)},
        f"{len(wrong)} of {len(looks)} texts have a wrong color: {wrong}")


# Checks that the line around each symbol of a cut description stands out from the page and is not gray, also on a
# disabled row.
def check_symbols(page, results, palette):
    open_category(page, LEVELS, page.click_element)
    looks = [(is_disabled, tuple(line), tuple(behind)) for is_disabled, line, behind in page.value(SYMBOL_LOOKS)]
    wrong = [look for look in looks if look[1] in (look[2], palette[GRAY])]
    results.check("Symbols of the descriptions in a contrast theme",
        not wrong and {is_disabled for is_disabled, *_ in looks} == {True, False},
        f"{len(wrong)} of {len(looks)} symbols have a wrong line: {wrong}")
    page.save_screenshot("Descriptions-in-contrast-theme")


# Opens the description of a disabled row and that of another one by the keyboard, and cuts each again. Checks that the
# texts of the first one have the gray of the theme and those of the other one the color of a text, that nothing of the
# button shows but the ring of the focus, and that the ring has a color of the theme and stands out from the page.
def check_open_descriptions(page, results, palette):
    open_category(page, LEVELS, page.click_element)

    for name, is_disabled, color in ((DISABLED_ROW, True, GRAY), (SCALE_MODE, False, PAGE_TEXT)):
        shown(page, button_of(name))
        press_enter_in_description(page, name, True)
        texts = page.value(f"{TEXTS_OF}({description_of(name)}).map(text => text.data)")
        looks = [look for look in texts_of(page) if look.text in texts]
        results.check(f"Open description of {name} in a contrast theme", len(looks) == len(texts) > 0
            and all((look.is_disabled, look.color) == (is_disabled, palette[color]) for look in looks),
            f"the looks of its {len(texts)} texts are {looks}, expected the color {palette[color]}")
        results.check_value(page, f"Invisible button of {name} in a contrast theme", f"{REST_OF}({button_of(name)})",
            NO_REST)
        faults = look_faults(page, name)
        *_, ring, _ = page.value(RING)
        results.check(f"Ring around the description of {name} in a contrast theme",
            not faults and tuple(ring) in palette.values(), f"the ring has the color {ring}, wrong: {faults}")
        page.save_screenshot(f"Description-of-{name.replace('/', '-')}-in-contrast-theme")
        press_enter_in_description(page, name, False)


# Checks of the controls of the kind that every color is one of the theme, that the line is gray only on a disabled one,
# that the thumb of a switch stands out from what fills it, and that a control that is on has another filling than one
# that is off. The looks have to hold each state.
def check_states(results, kind, looks, palette):
    controls = [look for look in looks if look.kind == kind]
    wrong = [look for look in controls if (look.line == palette[GRAY]) != look.is_disabled
        or kind == SWITCH and look.thumb == look.filling
        or any(color not in palette.values() for color in (look.line, look.filling, look.thumb))]
    results.check(f"Colors of each {kind} in a contrast theme", not wrong, f"wrong ones of {len(controls)}: {wrong}")
    fillings = {(is_on, is_disabled): {look.filling for look in controls
        if (look.is_on, look.is_disabled) == (is_on, is_disabled)}
        for is_on, is_disabled in product((True, False), repeat=2)}
    results.check(f"State of each {kind} in a contrast theme", all(fillings.values())
        and all(fillings[True, is_disabled].isdisjoint(fillings[False, is_disabled]) for is_disabled in (True, False)),
        f"the fillings, by whether the {kind} is on and whether it is disabled: {fillings}")


# Checks that each bar is drawn in the color of the theme and stands out from its track.
def check_bars(page, results, state, is_disabled, color):
    open_category(page, PROBABILITY, page.click_element)
    bars = bars_of(page)
    passed = [bar.is_disabled == is_disabled and bar.color == color and bar.track != color and bar.has_area
        for bar in bars]
    page.save_screenshot(f"Randomizer-weights-in-contrast-theme-{state}")
    results.check(f"Bars of the weights in a contrast theme {state}", len(passed) == BAR_COUNT and all(passed),
        f"the bars are {bars}, expected the color {color}")


# Runs every check of this file on the page, first as at a first start and then with most settings disabled.
def check_randomizer_contrast(page, results):
    start_with_focus(page)
    page.emulate_contrast_theme(True)
    open_randomizer(page, page.click_element)
    palette = {name: tuple(color) for name, color in zip(THEME_COLORS, page.value(PALETTE), strict=True)}
    results.check("Gray of its own in the contrast theme",
        all(palette[GRAY] != palette[name] for name in THEME_COLORS if name != GRAY), f"the theme has {palette}")
    check_texts(results, "at first", looks_in_categories(page, texts_of), palette)
    check_symbols(page, results, palette)
    check_open_descriptions(page, results, palette)
    states = looks_in_categories(page, states_of)
    check_bars(page, results, "at first", False, palette[HIGHLIGHT])
    disable_most(page)
    check_texts(results, "with most settings disabled", looks_in_categories(page, texts_of), palette)
    states += looks_in_categories(page, states_of)
    check_bars(page, results, "disabled", True, palette[GRAY])

    for kind in (SWITCH, OPTION):
        check_states(results, kind, states, palette)

    open_category(page, SPAWN_GROUPS, page.click_element)
    page.save_screenshot("Randomizer-disabled-in-contrast-theme")
