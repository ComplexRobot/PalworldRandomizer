# The checks of the link of a long description on the Randomizer Settings page in a real browser, for
# browser_subpath.py. A click of the mouse and a tap of a finger each show the whole description of one row and cut it
# again, also on a disabled row, and change no setting. The second click of a double-click does nothing. The link stays
# in the window when the description above it gets shorter, and an open description is still open after a look at
# another category. browser_randomizer_keyboard.py uses the links by the keyboard.
import time

from browser_app import IS_INSIDE, IS_VISIBLE, SETTLE_SECONDS, is_focused, wait_for_start
from browser_page import AREA_IN_REACH, NEXT_DRAWN, shown
from browser_pages import SCROLLER
from browser_panel_parts import strip_of
from browser_randomizer_parts import (COUNTS, LEVELS, LINK_COUNTS, LINKS, PROBABILITY, SAVED, VALUES, control_of,
    link_of, open_category, open_randomizer, press_link)
from browser_text_size import PHONE
from cases.border_cases import PANEL
from cases.randomizer_cases import LESS, MORE, SCALE_MODE

# The row whose description is the longest one, and the numbers of the paragraphs and of the items in its list that
# show, the word of its link and whether this is expanded, while the description is cut and while it shows whole.
CUT = [1, 0, MORE, "false"]
WHOLE = [1, 7, LESS, "true"]

# A row that is disabled at a first start, and one in the middle of its category with a list in its description.
DISABLED_ROW = "Enforce Vanilla w/Boss Levels"
MIDDLE_ROW = "Group Weight Mode"

# The width and the height of a small window of a computer in CSS pixels.
SMALL_WINDOW = (1000, 700)

# The seconds between two clicks or taps.
CLICK_SECONDS = 0.12

# How many descriptions of the category show whole, and what a use of a link must leave alone.
OPEN_COUNT = f"{LINKS}.filter(link => link.ariaExpanded === 'true').length"
SETTINGS = f"[{VALUES}, {SAVED}]"

# The name of the first row of the category with a control that a press would use right where the word was that cuts the
# description of the row, or null without one. Leaves every description cut.
ROW_OVER_CONTROL = f"""{LINKS}.find(link => {{
    link.click();
    link.scrollIntoView({{ block: 'center' }});
    const {{ left, top, width, height }} = link.getBoundingClientRect();
    link.click();
    const used = document.elementFromPoint(left + width / 2, top + height / 2)
        .closest('input, select, button, label');
    return used !== null && !(used.control ?? used).disabled;
}})?.closest('.setting-row').querySelector('.setting-label').textContent ?? null"""


# What CUT and WHOLE give for the description of the row with the name.
def look_of(name):
    return (f"(link => [...['p', 'li'].map(part => link.parentElement.querySelectorAll(part).length),"
        f" link.textContent, link.ariaExpanded])({link_of(name)})")


# Opens the longest description and then that of a disabled row by the press, and cuts both again. Checks that each row
# goes by itself and that no setting changes.
def check_presses(page, results, way, press):
    open_category(page, LEVELS, press)
    before = page.value(SETTINGS)
    results.check_value(page, f"Descriptions cut at first by {way}", f"[{LINKS}.length, {OPEN_COUNT}]",
        [LINK_COUNTS[LEVELS], 0])
    results.check_value(page, f"Longest description cut at first by {way}", look_of(SCALE_MODE), CUT)
    page.save_screenshot(f"Descriptions-cut-by-{way}")
    press_link(page, SCALE_MODE, press, True)
    results.check_value(page, f"Longest description opened by {way}", f"[{look_of(SCALE_MODE)}, {OPEN_COUNT}]",
        [WHOLE, 1])
    shown(page, f"{link_of(SCALE_MODE)}.closest('.setting-row')")
    page.save_screenshot(f"Description-open-by-{way}")
    results.check_value(page, f"Disabled row before its link is used by {way}", f"{control_of(DISABLED_ROW)}.disabled",
        True)
    press_link(page, DISABLED_ROW, press, True)
    results.check_value(page, f"Description of a disabled row opened by {way}", OPEN_COUNT, 2)
    press_link(page, DISABLED_ROW, press, False)
    shown(page, f"{link_of(DISABLED_ROW)}.closest('.setting-row')")
    page.save_screenshot(f"Link-of-a-disabled-row-by-{way}")
    press_link(page, SCALE_MODE, press, False)
    results.check_value(page, f"Longest description cut again by {way}", f"[{look_of(SCALE_MODE)}, {OPEN_COUNT}]",
        [CUT, 0])
    results.check_value(page, f"Settings left alone by the links by {way}", SETTINGS, before)


# Opens a category with a row that ROW_OVER_CONTROL finds, and returns the name of the row, or None without one.
def open_row_over_control(page, press):
    for title in (title for title, count in LINK_COUNTS.items() if count > 0):
        open_category(page, title, press)
        name = page.value(ROW_OVER_CONTROL)

        if name is not None:
            return name

    return None


# Opens and cuts a description by a double press each, of which only the first press counts. When the description gets
# shorter, a control comes under the pointer, which the second press must not use.
def check_double_presses(page, results, way, press, press_twice):
    name = open_row_over_control(page, press)
    results.check(f"Control under the second press by {way}", name is not None, f"below the link of {name}")

    if name is None:
        return

    link = link_of(name)
    before = page.value(SETTINGS)

    for word, count in ((MORE, 1), (LESS, 0)):
        page.value(f"{link}.scrollIntoView({{ block: 'center' }})")
        time.sleep(SETTLE_SECONDS)
        press_twice(page.area_of(link).center)
        time.sleep(SETTLE_SECONDS)
        results.check_value(page, f"One press of two counts on {word!r} of {name} by {way}",
            f"[{OPEN_COUNT}, {is_focused(link)}, {SETTINGS}]", [count, True, before])


# Cuts a description whose start lies above the window, and checks that the link is still there.
def check_place(page, results, way, press):
    open_category(page, PROBABILITY, press)
    press_link(page, MIDDLE_ROW, press, True)
    page.value(f"{link_of(MIDDLE_ROW)}.scrollIntoView({{ block: 'start' }})")
    page.value(NEXT_DRAWN)
    results.check_value(page, f"Start of the open description above the window by {way}",
        f"{link_of(MIDDLE_ROW)}.closest('.setting-row').getBoundingClientRect().top"
        f" < {SCROLLER}.getBoundingClientRect().top", True)
    press_link(page, MIDDLE_ROW, press, False)
    page.value(NEXT_DRAWN)
    results.check_value(page, f"Link in the window after the cut by {way}",
        f"(link => {IS_INSIDE}(link) && {AREA_IN_REACH}(link) !== null)({link_of(MIDDLE_ROW)})", True)


# Leaves a description open, checks that it is still open after a look at another category, and cuts it again.
def check_kept_open(page, results):
    open_category(page, LEVELS, page.click_element)
    press_link(page, SCALE_MODE, page.click_element, True)
    open_category(page, COUNTS, page.click_element)
    open_category(page, LEVELS, page.click_element)
    results.check_value(page, "Description still open after another category", f"[{look_of(SCALE_MODE)}, {OPEN_COUNT}]",
        [WHOLE, 1])
    press_link(page, SCALE_MODE, page.click_element, False)


# Runs every check of this file on the page once the app runs, first with the mouse and then with a finger on a phone.
def check_long_descriptions(page, results):
    wait_for_start(page)
    page.set_size(*SMALL_WINDOW)
    open_randomizer(page, page.click_element)
    check_presses(page, results, "mouse", page.click_element)
    check_place(page, results, "mouse", page.click_element)
    check_kept_open(page, results)
    page.set_size(*PHONE)
    page.wait_for(f"{IS_VISIBLE}({strip_of(PANEL)})", True)
    check_double_presses(page, results, "mouse", page.click_element,
        lambda point: page.double_click(point, CLICK_SECONDS))
    page.become_phone(*PHONE)
    check_presses(page, results, "finger", page.tap_element)
    check_double_presses(page, results, "finger", page.tap_element,
        lambda point: page.tap_twice(point, point, CLICK_SECONDS))
    check_place(page, results, "finger", page.tap_element)
