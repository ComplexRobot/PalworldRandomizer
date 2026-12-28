# The checks of the Randomizer Settings page in small windows and with large text in a real browser, for
# browser_subpath.py: in a wide window, and in the least window of the desktop app and on two phones, these at text
# sizes of 100, 150 and 200 percent. Every category shows each text whole, nothing overlaps, nothing needs scrolling
# sideways, and the user reaches each control. The control stands at the right of the texts of its row on a wide page
# and below them on a narrow one, and no switch stands beside one of several numbers that it is for.
from browser_app import SHOWN_PAGE, TOLERANCE, wait_for_start
from browser_category_parts import CUT_DROPDOWNS, RANDOMIZER_CATEGORIES
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_page import NEXT_DRAWN
from browser_phone import CONTROL_FAULTS
from browser_randomizer_parts import (CATEGORY, CONTROL_COUNTS, CONTROLS, NAME_OF, PROBABILITY, open_category,
    open_randomizer)
from browser_text_size import CUT_TEXTS, LARGE, PHONE, STANDARD
from desktop.least_window import LEAST_SIZE

# The width and the height of a phone that is larger than PHONE, in CSS pixels.
LARGER_PHONE = (390, 844)

# The text sizes of the small windows in CSS pixels. MEDIUM is one of 150 percent.
MEDIUM = 24
TEXT_SIZES = (STANDARD, MEDIUM, LARGE)

# The seconds in which the page draws an opened category.
DRAW_SECONDS = 2

# The names of the controls in the rows whose number of controls needs the whole width of every page.
WHOLE_ROWS = {PROBABILITY: ["Weight Of Each Rarity"]}

# Where the controls of a row stand beside its texts.
RIGHT = "right"
BELOW = "below"
ELSEWHERE = "elsewhere"

# The name of each row with controls beside its texts, and where these stand. At the right they end where the row does.
PLACES = f"""[...{CATEGORY}.querySelectorAll('.setting-row')].flatMap(row => {{
    const parts = [row, row.firstElementChild, row.querySelector(':scope > .setting-control')];

    if (parts[2] === null) {{
        return [];
    }}

    const [whole, texts, controls] = parts.map(part => part.getBoundingClientRect());
    const isRight = controls.left >= texts.right - {TOLERANCE} && controls.top < texts.bottom
        && Math.abs(controls.right - whole.right) <= {TOLERANCE};
    const isBelow = controls.top >= texts.bottom - {TOLERANCE};
    return [[row.querySelector('.setting-label').textContent, isRight ? '{RIGHT}' : isBelow ? '{BELOW}'
        : '{ELSEWHERE}']];
}})"""

# The names of the switches that stand in the line of a number while another number of their row stands in another line.
STRAY_SWITCHES = f"""[...{CATEGORY}.querySelectorAll('.setting-control')].flatMap(controls => {{
    const numbers = [...controls.querySelectorAll('[role=spinbutton]')].map(number => number.getBoundingClientRect());
    return [...controls.querySelectorAll('[role=switch]')].filter(control => {{
        const {{ top, bottom }} = control.getBoundingClientRect();
        const beside = numbers.filter(number => number.top < bottom && number.bottom > top);
        return beside.length > 0 && beside.length < numbers.length;
    }}).map({NAME_OF});
}})"""

# Each two texts, controls or bars of the category that overlap.
OVERLAPS = f"""(() => {{
    const texts = document.createTreeWalker({CATEGORY}, NodeFilter.SHOW_TEXT);
    const parts = [...{CATEGORY}.querySelectorAll('input, select, .weight-bar')]
        .map(part => [part.ariaLabel ?? part.className, part.getBoundingClientRect()]);

    while (texts.nextNode()) {{
        const range = document.createRange();
        range.selectNodeContents(texts.currentNode);

        if (texts.currentNode.parentElement.closest('select') === null) {{
            parts.push([texts.currentNode.data, range.getBoundingClientRect()]);
        }}
    }}

    const share = (first, second, start, end) =>
        Math.min(first[end], second[end]) - Math.max(first[start], second[start]) > {TOLERANCE};
    const meet = (first, second) => share(first, second, 'left', 'right') && share(first, second, 'top', 'bottom');
    return parts.flatMap(([name, area], place) => parts.slice(place + 1)
        .filter(([, other]) => meet(area, other)).map(([other]) => `${{name}} and ${{other}}`));
}})()"""

# The number boxes of the category that are narrower than their number or than the greatest one that they take, which
# has four decimals more in a box for decimals.
CUT_NUMBERS = f"""{CONTROLS}.filter(control => control.role === 'spinbutton').flatMap(box => {{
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
    const longest = box.ariaValueMax + (box.inputMode === 'decimal' ? '.9999' : '');
    const width = Math.max(widthOf(box.value), widthOf(longest));
    probe.remove();
    const sides = [style.borderLeftWidth, style.borderRightWidth, style.paddingLeft, style.paddingRight];
    const room = sides.map(Number.parseFloat).reduce((left, side) => left - side, box.getBoundingClientRect().width);
    return width > room + {TOLERANCE} ? [`${{{NAME_OF}(box)}}: ${{width}} pixels in ${{room}}`] : [];
}})"""

# The parts of the page around and in the category that scroll sideways, by their classes.
WIDE_PARTS = f"""[document.scrollingElement, ...document.querySelectorAll('.window, .content'), {SHOWN_PAGE},
    ...{SHOWN_PAGE}.querySelectorAll('.docked-part, .main-part, .randomizer-category, .randomizer-category *')]
    .filter(part => !part.matches('input, select, option') && part.scrollWidth > part.clientWidth + {TOLERANCE}
        && getComputedStyle(part).display !== 'inline')
    .map(part => part.className || part.localName)"""


# Checks the open category: every control in reach, every text, number and choice whole, no overlap, no switch beside
# one of its numbers alone and nothing wider than its place. The state names the category and the window.
def check_whole(page, results, title, state):
    results.check_value(page, f"Number of controls {state}", f"{CONTROLS}.length", CONTROL_COUNTS[title], DRAW_SECONDS)
    results.check_value(page, f"Controls in reach {state}", f"{CONTROL_FAULTS}('.randomizer-category')", [],
        DRAW_SECONDS)
    results.check_value(page, f"Texts, numbers and choices whole {state}",
        f"[{CUT_TEXTS}, {CUT_NUMBERS}, {CUT_DROPDOWNS}]", [[], [], []], DRAW_SECONDS)
    results.check_value(page, f"No overlap {state}", OVERLAPS, [], DRAW_SECONDS)
    results.check_value(page, f"No switch beside one of its numbers {state}", STRAY_SWITCHES, [], DRAW_SECONDS)
    results.check_value(page, f"Nothing to scroll sideways {state}", WIDE_PARTS, [], DRAW_SECONDS)


# Checks where the controls of the open category stand. The place is None in a window in which each row decides by the
# width of its own controls.
def check_places(page, results, title, state, place):
    places = page.value(PLACES)
    wrong = [(name, found) for name, found in places if found == ELSEWHERE or place is not None
        and found != (BELOW if name in WHOLE_ROWS.get(title, []) else place)]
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
        check_places(page, results, title, state, place)
        page.save_screenshot(f"Randomizer-{title}-{window}-{pixels}")


# Runs the checks of the windows of a computer on the page once the app runs.
def check_randomizer_sizes(page, results):
    wait_for_start(page)
    open_randomizer(page, page.click_element)
    check_window(page, results, "a wide window", STANDARD, page.click_element, RIGHT)
    show_window(page, DRAWN_BUTTONS)
    page.set_size(*LEAST_SIZE)

    for pixels in TEXT_SIZES:
        check_window(page, results, "the least window", pixels, page.click_element,
            None if pixels == STANDARD else BELOW)


# Runs the checks of the phones on the page once the app runs.
def check_randomizer_phone(page, results):
    wait_for_start(page)
    page.become_phone(*PHONE)
    open_randomizer(page, page.tap_element)

    for size in (PHONE, LARGER_PHONE):
        page.become_phone(*size)

        for pixels in TEXT_SIZES:
            check_window(page, results, f"a phone {size[0]} wide", pixels, page.tap_element, BELOW)
