# The checks of the Randomizer Settings page in small windows and with large text in a real browser, for
# browser_subpath.py: in a wide window, and in the least window of the desktop app and on two phones, these at text
# sizes of 100, 150 and 200 percent. Every category shows each text whole, nothing overlaps, nothing needs scrolling
# sideways, and the user reaches each control. The control stands at the right of the texts of its row on a wide page
# and below them on a narrow one, and no switch stands beside one of several numbers that it is for. All that also holds
# while the longest description of the page shows whole.
from enum import StrEnum

from browser_app import SHOWN_PAGE, TEXTS_OF, TOLERANCE, wait_for_start
from browser_category_parts import CUT_DROPDOWNS, RANDOMIZER_CATEGORIES
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_page import NEXT_DRAWN
from browser_phone import CONTROL_FAULTS
from browser_randomizer_parts import (CATEGORY, CATEGORY_SELECTOR, CONTROL_COUNTS, CONTROLS, LEVELS, NAME_OF,
    NUMBER_ROLE, SWITCH_ROLE, SYMBOL_SELECTOR, WEIGHT_ROW, last_part_of, open_category, open_description,
    open_randomizer, press_in_description)
from browser_text_size import CUT_TEXTS, LARGE, LARGER_PHONE, PHONE, STANDARD
from cases.randomizer_cases import SCALE_MODE
from desktop.least_window import LEAST_SIZE

# The text sizes of the small windows in CSS pixels. MEDIUM is one of 150 percent.
MEDIUM = 24
TEXT_SIZES = (STANDARD, MEDIUM, LARGE)

# The seconds in which the page draws an opened category.
DRAW_SECONDS = 2

# The one row whose controls need the whole width of every page.
WHOLE_ROW = WEIGHT_ROW

# The selector of the part of a row that holds its controls.
ROW_CONTROLS = ".setting-control"


# Where the controls of a row stand beside its texts.
class _Place(StrEnum):
    RIGHT = "right"
    BELOW = "below"
    ELSEWHERE = "elsewhere"


# The name of each row with controls beside its texts, and where these stand. At the right they end where the row does.
PLACES = f"""[...{CATEGORY}.querySelectorAll('.setting-row')].flatMap(row => {{
    const parts = [row, row.firstElementChild, row.querySelector(':scope > {ROW_CONTROLS}')];

    if (parts[2] === null) {{
        return [];
    }}

    const [whole, texts, controls] = parts.map(part => part.getBoundingClientRect());
    const isRight = controls.left >= texts.right - {TOLERANCE} && controls.top < texts.bottom
        && Math.abs(controls.right - whole.right) <= {TOLERANCE};
    const isBelow = controls.top >= texts.bottom - {TOLERANCE};
    return [[row.querySelector('.setting-label').textContent, isRight ? '{_Place.RIGHT}'
        : isBelow ? '{_Place.BELOW}' : '{_Place.ELSEWHERE}']];
}})"""

# The names of the switches that stand in the line of a number while another number of their row stands in another line.
STRAY_SWITCHES = f"""[...{CATEGORY}.querySelectorAll('{ROW_CONTROLS}')].flatMap(controls => {{
    const numbers = [...controls.querySelectorAll('[role={NUMBER_ROLE}]')]
        .map(number => number.getBoundingClientRect());
    return [...controls.querySelectorAll('[role={SWITCH_ROLE}]')].filter(control => {{
        const {{ top, bottom }} = control.getBoundingClientRect();
        const beside = numbers.filter(number => number.top < bottom && number.bottom > top);
        return beside.length > 0 && beside.length < numbers.length;
    }}).map({NAME_OF});
}})"""

# Each two lines of texts, controls or bars of the category that overlap, where the symbol of a cut description counts
# as a control. A text of several lines counts line by line, because the symbol stands beside the last one.
OVERLAPS = f"""(() => {{
    const controls = [...{CATEGORY}.querySelectorAll('input, select, .weight-bar, {SYMBOL_SELECTOR}')]
        .map(part => [part.ariaLabel ?? part.className, part.getBoundingClientRect()]);
    const linesOf = text => {{
        const range = document.createRange();
        range.selectNodeContents(text);
        return [...range.getClientRects()].map(line => [text.data, line]);
    }};
    const texts = {TEXTS_OF}({CATEGORY}).filter(text => text.parentElement.closest('select') === null)
        .flatMap(linesOf);
    const parts = [...controls, ...texts];
    const share = (first, second, start, end) =>
        Math.min(first[end], second[end]) - Math.max(first[start], second[start]) > {TOLERANCE};
    const meet = (first, second) => share(first, second, 'left', 'right') && share(first, second, 'top', 'bottom');
    return parts.flatMap(([name, area], place) => parts.slice(place + 1)
        .filter(([, other]) => meet(area, other)).map(([other]) => `${{name}} and ${{other}}`));
}})()"""

# The number boxes of the category that are narrower than their number or than the greatest one that they take, which
# has four decimals more in a box for decimals.
CUT_NUMBERS = f"""{CONTROLS}.filter(control => control.role === '{NUMBER_ROLE}').flatMap(box => {{
    const style = getComputedStyle(box);
    const {{ fontFamily, fontSize, fontWeight, fontVariantNumeric, letterSpacing }} = style;
    const probe = document.createElement('span');
    Object.assign(probe.style, {{ fontFamily, fontSize, fontWeight, fontVariantNumeric, letterSpacing,
        position: 'absolute', visibility: 'hidden', whiteSpace: 'pre' }});
    const widthOf = text => {{
        probe.textContent = text;
        return probe.getBoundingClientRect().width;
    }};
    document.body.append(probe);
    const longest = `${{box.ariaValueMax}}${{box.inputMode === 'decimal' ? '.9999' : ''}}`;
    const width = Math.max(widthOf(box.value), widthOf(longest));
    probe.remove();
    const sides = [style.borderLeftWidth, style.borderRightWidth, style.paddingLeft, style.paddingRight];
    const room = sides.map(Number.parseFloat).reduce((left, side) => left - side, box.getBoundingClientRect().width);
    return width > room + {TOLERANCE} ? [`${{{NAME_OF}(box)}}: ${{width}} pixels in ${{room}}`] : [];
}})"""

# The parts of the page around and in the category that scroll sideways, by their classes.
WIDE_PARTS = f"""[document.scrollingElement, ...document.querySelectorAll('.window, .content'), {SHOWN_PAGE},
    ...{SHOWN_PAGE}.querySelectorAll('.docked-part, .main-part, {CATEGORY_SELECTOR}, {CATEGORY_SELECTOR} *')]
    .filter(part => !part.matches('input, select, option') && part.scrollWidth > part.clientWidth + {TOLERANCE}
        && getComputedStyle(part).display !== 'inline')
    .map(part => part.className || part.localName)"""


# Checks the open category: every control in reach, every text, number and choice whole, no overlap, no switch beside
# one of its numbers alone and nothing wider than its place. The state names the category and the window.
def check_whole(page, results, title, state):
    results.check_value(page, f"Number of controls {state}", f"{CONTROLS}.length", CONTROL_COUNTS[title], DRAW_SECONDS)
    results.check_value(page, f"Controls in reach {state}", f"{CONTROL_FAULTS}('{CATEGORY_SELECTOR}')", [],
        DRAW_SECONDS)
    results.check_value(page, f"Texts, numbers and choices whole {state}",
        f"[{CUT_TEXTS}, {CUT_NUMBERS}, {CUT_DROPDOWNS}]", [[], [], []], DRAW_SECONDS)
    results.check_value(page, f"No overlap {state}", OVERLAPS, [], DRAW_SECONDS)
    results.check_value(page, f"No switch beside one of its numbers {state}", STRAY_SWITCHES, [], DRAW_SECONDS)
    results.check_value(page, f"Nothing to scroll sideways {state}", WIDE_PARTS, [], DRAW_SECONDS)


# Checks where the controls of the open category stand. The place is None in a window in which each row decides by the
# width of its own controls.
def check_places(page, results, state, place):
    places = page.value(PLACES)
    wrong = [(name, found) for name, found in places if found == _Place.ELSEWHERE or place is not None
        and found != (_Place.BELOW if name == WHOLE_ROW else place)]
    results.check(f"Places of the controls {state}", len(places) > 0 and not wrong,
        f"of {len(places)} rows, these stand elsewhere than {place or 'at the right or below'}: {wrong}")


# Opens each category with the way to press a button, and checks it in the window of the name and with the text size.
def check_window(page, results, window, pixels, press, place):
    page.set_text_size(pixels)
    page.value(NEXT_DRAWN)

    for title in RANDOMIZER_CATEGORIES:
        state = f"of {title} in {window} with text of {pixels} pixels"
        open_category(page, title, press)
        check_whole(page, results, title, state)
        check_places(page, results, state, place)
        page.save_screenshot(f"Randomizer-{title}-{window}-{pixels}")

        if title == LEVELS:
            open_description(page, SCALE_MODE, press)
            check_whole(page, results, title, f"with an open description {state}")
            check_places(page, results, f"with an open description {state}", place)
            page.save_screenshot(f"Randomizer-open-description-{window}-{pixels}")
            press_in_description(page, SCALE_MODE, press, last_part_of(SCALE_MODE), False)


# Runs the checks of the windows of a computer on the page once the app runs.
def check_randomizer_sizes(page, results):
    wait_for_start(page)
    open_randomizer(page, page.click_element)
    check_window(page, results, "a wide window", STANDARD, page.click_element, _Place.RIGHT)
    show_window(page, DRAWN_BUTTONS)
    page.set_size(*LEAST_SIZE)

    for pixels in TEXT_SIZES:
        check_window(page, results, "the least window", pixels, page.click_element,
            None if pixels == STANDARD else _Place.BELOW)


# Runs the checks of the phones on the page once the app runs.
def check_randomizer_phone(page, results):
    wait_for_start(page)
    page.become_phone(*PHONE)
    open_randomizer(page, page.tap_element)

    for size in (PHONE, LARGER_PHONE):
        page.become_phone(*size)

        for pixels in TEXT_SIZES:
            check_window(page, results, f"a phone {size[0]} wide", pixels, page.tap_element, _Place.BELOW)
