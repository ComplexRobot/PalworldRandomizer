# The checks of the long descriptions on the Randomizer Settings page in a real browser, for browser_subpath.py. The
# button of a cut description shows the whole one, and a click on the text or a tap shows or cuts it as well, also on a
# disabled row. None of them changes a setting. A drag over the text selects it and leaves it cut or open, and the
# second click of a double-click does nothing. The button stands on the line of the last word in windows of many widths,
# and an open description has no button in sight. The window scrolls to a description that gets cut above it, and shows
# the whole button with the ring of the focus after a cut by the keyboard past either edge. An open description is still
# open after a look at another category. browser_randomizer_keyboard.py uses each button by the keyboard.
import time

from browser_app import (APP_RING, IS_INSIDE, IS_VISIBLE, SETTLE_SECONDS, TEXTS_OF, focus_and_ring, is_focused,
    start_with_focus)
from browser_contrast import NUMBERS_OF
from browser_page import AREA_IN_REACH, NEXT_DRAWN, shown
from browser_pages import SCROLLER
from browser_panel_parts import strip_of
from browser_randomizer_parts import (BUTTONS, CONTROLS, COUNTS, LAST_PART_OF, LEVELS, LONG_COUNTS, LONG_DESCRIPTION,
    PROBABILITY, SAVED, SYMBOL_SELECTOR, VALUES, button_of, control_of, description_of, last_part_of, open_category,
    open_description, open_randomizer, press_enter_in_description, press_in_description)
from browser_text_size import PHONE
from cases.border_cases import PANEL
from cases.randomizer_cases import SCALE_MODE
from driver.point import Point

# What the longest description shows while it is cut and while it is whole: the numbers of its paragraphs and of the
# items in its list, whether a symbol shows, and whether its button tells that it is expanded.
CUT = [0, 0, True, "false"]
WHOLE = [1, 7, False, "true"]

# A row that is disabled at a first start, and one in the middle of its category with a list in its description.
DISABLED_ROW = "Enforce Vanilla w/Boss Levels"
MIDDLE_ROW = "Group Weight Mode"

# The titles of the categories with a long description.
LONG_CATEGORIES = tuple(title for title, count in LONG_COUNTS.items() if count > 0)

# The width and the height of a small window of a computer in CSS pixels, those of a low one in which the start of the
# description of MIDDLE_ROW fits on one line, and the widths of the windows in which the checks look for the button at
# the end of each text.
SMALL_WINDOW = (1000, 700)
LOW_WINDOW = (1400, 420)
WIDTHS = range(320, 1001, 40)

# How far the middle of a button lies above or below that of the last letter in its line at most, in CSS pixels, and by
# how many lines a text can differ from a whole number of them.
MIDDLE_TOLERANCE = 2
LINE_TOLERANCE = 0.05

# The seconds between two clicks or taps.
CLICK_SECONDS = 0.12

# Where a drag over a text starts and ends, in CSS pixels from its left side, and how far below its top.
DRAG_START = 4
DRAG_END = 120
DRAG_DEPTH = 8

# How far a press on a line of a text lies from the start of the line, in CSS pixels.
LINE_DEPTH = 24

# How many descriptions of the category show whole, and what a use of a description must leave alone.
OPEN_COUNT = f"{BUTTONS}.filter(button => button.ariaExpanded === 'true').length"
SETTINGS = f"[{VALUES}, {SAVED}]"

# Whether the page has selected a text.
HAS_SELECTION = "getSelection().toString() !== ''"

# The function that gives what still shows of the button of an open description: the pixels that the description is
# higher than its texts, the width of the border and the opacity of the background.
REST_OF = f"""(button => {{
    const description = button.closest('{LONG_DESCRIPTION}').getBoundingClientRect();
    const {{ borderTopWidth, backgroundColor }} = getComputedStyle(button);
    return [Math.round(description.bottom - {LAST_PART_OF}(button).getBoundingClientRect().bottom), borderTopWidth,
        {NUMBERS_OF}(backgroundColor)[3] ?? 1];
}})"""
NO_REST = [0, "0px", 0]

# The function that gives how many lines high the description is.
LINES_OF = """(description => description.getBoundingClientRect().height
    / Number.parseFloat(getComputedStyle(description).lineHeight))"""

# The function that gives the edges of the area that scrolls, upper and lower, past which the button or its ring
# reaches.
PASSED_EDGES = f"""(button => {{
    const [own, view] = [button, {SCROLLER}].map(part => part.getBoundingClientRect());
    const {{ outlineWidth, outlineOffset }} = getComputedStyle(button);
    const ring = Math.max(0, Number.parseFloat(outlineWidth) + Number.parseFloat(outlineOffset));
    return [['upper', own.top - ring < view.top], ['lower', own.bottom + ring > view.bottom]]
        .filter(([, isPassed]) => isPassed).map(([edge]) => edge);
}})"""

# The function that gives the names of the buttons of cut descriptions that do not stand right of the last letter, level
# with it, or that make their line higher than the others.
WRONG_ENDS = f"""(buttons => buttons.filter(button => {{
    const description = button.closest('{LONG_DESCRIPTION}');
    const text = description.firstChild;
    const letter = document.createRange();
    letter.setStart(text, text.length - 1);
    letter.setEnd(text, text.length);
    const [last, own] = [letter, button].map(part => part.getBoundingClientRect());
    const lines = {LINES_OF}(description);
    return own.left < last.right || Math.abs(own.top + own.bottom - last.top - last.bottom) > 2 * {MIDDLE_TOLERANCE}
        || Math.abs(lines - Math.round(lines)) > {LINE_TOLERANCE};
}}).map(button => button.ariaLabel))"""

# The function that scrolls the description around the button to the middle of the window, and gives a point near the
# start of each of its lines.
LINE_POINTS = f"""(button => {{
    const description = button.closest('{LONG_DESCRIPTION}');
    description.scrollIntoView({{ block: 'center' }});
    return {TEXTS_OF}(description).flatMap(text => {{
        const range = document.createRange();
        range.selectNodeContents(text);
        return [...range.getClientRects()].map(line => [line.left + {LINE_DEPTH}, (line.top + line.bottom) / 2]);
    }});
}})"""

# The name of the first row of the category with a control that a press would use right where a line of its open
# description was before the cut, with the number of that line, or null without one. Leaves every description cut.
ROW_OVER_CONTROL = f"""{BUTTONS}.flatMap(button => {{
    button.click();
    const count = {LINE_POINTS}(button).length;
    button.click();
    const place = Array.from({{ length: count }}, (_, line) => line).find(line => {{
        button.click();
        const point = {LINE_POINTS}(button)[line];
        button.click();
        const used = document.elementFromPoint(...point)?.closest('input, select, button, label') ?? null;
        return used !== null && !button.contains(used) && !(used.control ?? used).disabled;
    }});
    return place === undefined ? []
        : [[button.closest('.setting-row').querySelector('.setting-label').textContent, place]];
}})[0] ?? null"""


# What CUT and WHOLE give for the description of the row with the name.
def look_of(name):
    return (f"(button => [...['p', 'li'].map(part => {description_of(name)}.querySelectorAll(part).length),"
        f" button.querySelector('{SYMBOL_SELECTOR}') !== null, button.ariaExpanded])({button_of(name)})")


# Opens the longest description by its button and by its text, and that of a disabled row by its button, and cuts each
# again by its text. Checks that each row goes by itself and that no setting changes.
def check_presses(page, results, way, press):
    open_category(page, LEVELS, press)
    before = page.value(SETTINGS)
    results.check_value(page, f"Descriptions cut at first by {way}", f"[{BUTTONS}.length, {OPEN_COUNT}]",
        [LONG_COUNTS[LEVELS], 0])
    page.save_screenshot(f"Descriptions-cut-by-{way}")

    for part, element in (("button", button_of(SCALE_MODE)), ("text", description_of(SCALE_MODE))):
        results.check_value(page, f"Longest description cut before a press on its {part} by {way}",
            look_of(SCALE_MODE), CUT)
        press_in_description(page, SCALE_MODE, press, element, True)
        results.check_value(page, f"Longest description opened on its {part} by {way}",
            f"[{look_of(SCALE_MODE)}, {OPEN_COUNT}, {REST_OF}({button_of(SCALE_MODE)})]", [WHOLE, 1, NO_REST])
        shown(page, f"{button_of(SCALE_MODE)}.closest('.setting-row')")
        page.save_screenshot(f"Description-open-on-its-{part}-by-{way}")
        press_in_description(page, SCALE_MODE, press, description_of(SCALE_MODE), False)

    open_description(page, SCALE_MODE, press)
    results.check_value(page, f"Disabled row before its description is used by {way}",
        f"{control_of(DISABLED_ROW)}.disabled", True)
    open_description(page, DISABLED_ROW, press)
    results.check_value(page, f"Description of a disabled row opened by {way}", OPEN_COUNT, 2)
    press_in_description(page, DISABLED_ROW, press, description_of(DISABLED_ROW), False)
    results.check_value(page, f"Description of a disabled row cut by {way}", OPEN_COUNT, 1)
    press_in_description(page, SCALE_MODE, press, description_of(SCALE_MODE), False)
    results.check_value(page, f"Longest description cut again by {way}", f"[{look_of(SCALE_MODE)}, {OPEN_COUNT}]",
        [CUT, 0])
    results.check_value(page, f"Settings left alone by the descriptions by {way}", SETTINGS, before)


# Drags over the longest description while it is cut and while it is open, which selects a part of it and changes
# nothing else. Checks that the next plain click on the selected text counts.
def check_drags(page, results):
    open_category(page, LEVELS, page.click_element)

    for state, look, other in (("cut", CUT, WHOLE), ("open", WHOLE, CUT)):
        area = page.area_of(shown(page, description_of(SCALE_MODE)))
        start = Point(area.left + DRAG_START, area.top + DRAG_DEPTH)
        page.drag_by_mouse(start, Point(area.left + DRAG_END, start.top))
        time.sleep(SETTLE_SECONDS)
        results.check_value(page, f"Text selected by a drag over a description that is {state}",
            f"[{HAS_SELECTION}, {look_of(SCALE_MODE)}]", [True, look])
        page.click(Point((start.left + area.left + DRAG_END) / 2, start.top))
        results.check_value(page, f"Click on the selected text of a description that was {state}", look_of(SCALE_MODE),
            other)
        time.sleep(SETTLE_SECONDS)


# Checks in windows of WIDTHS that the button of each cut description stands on the line of its last word.
def check_lines(page, results):
    for title in LONG_CATEGORIES:
        page.set_size(*SMALL_WINDOW)
        open_category(page, title, page.click_element)

        for width in WIDTHS:
            page.set_size(width, SMALL_WINDOW[1])
            results.check_value(page, f"Buttons of {title} on the line of the last word in a window {width} wide",
                f"[{BUTTONS}.length, {WRONG_ENDS}({BUTTONS})]", [LONG_COUNTS[title], []])

    page.set_size(*SMALL_WINDOW)


# Opens a category with a row that ROW_OVER_CONTROL finds, and returns what it gives, or None without one.
def open_row_over_control(page, press):
    for title in LONG_CATEGORIES:
        open_category(page, title, press)
        found = page.value(ROW_OVER_CONTROL)

        if found is not None:
            return found

    return None


# Opens a description on its button and cuts it on one of its lines by a double press each, of which only the first
# press counts. When the description gets shorter, a control comes under the pointer, which the second press must leave
# alone.
def check_double_presses(page, results, way, press, press_twice):
    found = open_row_over_control(page, press)
    results.check(f"Control under the second press by {way}", found is not None, f"below the row and the line {found}")

    if found is None:
        return

    name, line = found
    before = page.value(SETTINGS)

    for part, is_open in (("button", True), ("text", False)):
        points = page.value(f"{LINE_POINTS}({button_of(name)})")
        time.sleep(SETTLE_SECONDS)
        press_twice(page.area_of(button_of(name)).center if is_open else Point(*points[line]))
        time.sleep(SETTLE_SECONDS)
        results.check_value(page, f"One press of two counts on the {part} of {name} by {way}",
            f"[{OPEN_COUNT}, {is_focused(button_of(name))}, {CONTROLS}.includes(document.activeElement), {SETTINGS}]",
            [int(is_open), is_open, False, before])


# Opens a description, which scrolls nothing, and cuts it while its start lies above the window. Checks that the window
# then shows its button.
def check_place(page, results, way, press):
    open_category(page, PROBABILITY, press)
    shown(page, button_of(MIDDLE_ROW))
    place = page.value(f"{SCROLLER}.scrollTop")
    open_description(page, MIDDLE_ROW, press)
    page.value(NEXT_DRAWN)
    results.check_value(page, f"Window left alone by an opened description by {way}", f"{SCROLLER}.scrollTop", place)
    page.value(f"{last_part_of(MIDDLE_ROW)}.scrollIntoView({{ block: 'start' }})")
    page.value(NEXT_DRAWN)
    results.check_value(page, f"Start of the open description above the window by {way}",
        f"{description_of(MIDDLE_ROW)}.getBoundingClientRect().top < {SCROLLER}.getBoundingClientRect().top", True)
    press_in_description(page, MIDDLE_ROW, press, last_part_of(MIDDLE_ROW), False)
    page.value(NEXT_DRAWN)
    results.check_value(page, f"Button in the window after the cut by {way}",
        f"(button => {IS_INSIDE}(button) && {AREA_IN_REACH}(button) !== null)({button_of(MIDDLE_ROW)})", True)


# Opens a description by the keyboard and cuts it again while its start lies above the window, and then while it lies
# below the window. Checks that the window shows the whole button with its ring after each cut.
def check_keyboard_cuts(page, results):
    page.set_size(*LOW_WINDOW)
    open_category(page, PROBABILITY, page.click_element)
    button, description = button_of(MIDDLE_ROW), description_of(MIDDLE_ROW)
    results.check_value(page, "Lines of a cut description in a low window", f"Math.round({LINES_OF}({description}))", 1)
    label = f"{description}.closest('.setting-row').querySelector('.setting-label')"

    for edge, part, side in (("upper", last_part_of(MIDDLE_ROW), "start"), ("lower", label, "end")):
        press_enter_in_description(page, MIDDLE_ROW, True)
        page.value(f"{part}.scrollIntoView({{ block: '{side}' }})")
        results.check_value(page, f"Open description past the {edge} edge", f"{PASSED_EDGES}({button})", [edge])
        press_enter_in_description(page, MIDDLE_ROW, False)
        page.value(NEXT_DRAWN)
        results.check_value(page, f"Button with its ring whole after a cut past the {edge} edge",
            f"[...{focus_and_ring(button)}, {PASSED_EDGES}({button})]", [True, APP_RING, []])
        page.save_screenshot(f"Description-cut-past-the-{edge}-edge")

    page.set_size(*SMALL_WINDOW)


# Leaves a description open, checks that it is still open after a look at another category, and cuts it again.
def check_kept_open(page, results):
    open_category(page, LEVELS, page.click_element)
    open_description(page, SCALE_MODE, page.click_element)
    open_category(page, COUNTS, page.click_element)
    open_category(page, LEVELS, page.click_element)
    results.check_value(page, "Description still open after another category", f"[{look_of(SCALE_MODE)}, {OPEN_COUNT}]",
        [WHOLE, 1])
    press_in_description(page, SCALE_MODE, page.click_element, description_of(SCALE_MODE), False)


# Runs every check of this file on the page once the app runs, first with the mouse and then with a finger on a phone.
def check_long_descriptions(page, results):
    start_with_focus(page)
    page.set_size(*SMALL_WINDOW)
    open_randomizer(page, page.click_element)
    check_presses(page, results, "mouse", page.click_element)
    check_drags(page, results)
    check_place(page, results, "mouse", page.click_element)
    check_keyboard_cuts(page, results)
    check_kept_open(page, results)
    check_lines(page, results)
    page.set_size(*PHONE)
    page.wait_for(f"{IS_VISIBLE}({strip_of(PANEL)})", True)
    check_double_presses(page, results, "mouse", page.click_element,
        lambda point: page.double_click(point, CLICK_SECONDS))
    page.become_phone(*PHONE)
    check_presses(page, results, "finger", page.tap_element)
    check_double_presses(page, results, "finger", page.tap_element,
        lambda point: page.tap_twice(point, point, CLICK_SECONDS))
    check_place(page, results, "finger", page.tap_element)
