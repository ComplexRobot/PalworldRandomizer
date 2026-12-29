# The checks of the app on a phone in a real browser, for browser_subpath.py. They run on a page with one tab, in the
# size, on the touch screen and in the mobile mode of a phone, which stands upright first and lies sideways then. A
# finger alone does each time what a user does with the app, and each state that it reaches is searched for controls
# that lie outside the screen, that something covers or that are too small for a finger.
import json

from browser_app import (CLOSE_TOAST, FONT_SIZE_OF, IS_VISIBLE, NOT_IN_HIDDEN, NOTE_SCROLL_PLACES, PAGE_AREA,
    PAGE_ERROR, PLUS, SEARCH_BOX, SHOWN_PAGE, TOLERANCE, meet_error, page_button, wait_for_start)
from browser_category_parts import (CATEGORIES, CUT_DROPDOWNS, LICENSES_CATEGORY, SETUP, categories_with,
    category_button)
from browser_dates import NARROW_COLUMNS, check_bad_format, check_letters
from browser_language_list import LANGUAGE_BUTTON, LIST_IN_WINDOW, language_row
from browser_languages import BUTTON_FLAG, FIRST_FLAG, SECOND_FLAG
from browser_page import AREA_IN_REACH
from browser_panel_parts import strip_of
from browser_pages import ERROR_TITLE, FIRST_TAB, LICENSES, SHOWS_LICENSES, UNZOOMED_TEXT_SIZE, check_state
from browser_randomizer_parts import DESCRIPTION_PARTS, LONG_DESCRIPTION
from browser_strip_layout import LAST_TAB, SETTINGS_BUTTON
from browser_text_size import CUT_TEXTS, LARGE
from cases.border_cases import PANEL
from cases.new_tab_page import FOUND_PAGE, NEW_TAB, PAGES, SEARCH, SETTINGS_PAGE
from driver.point import Point

# The width and the height that Chrome on an upright screen of 360 by 800 CSS pixels leaves the page.
UPRIGHT_SIZE = (360, 696)

# How the user holds the phone, with the size of the page on that screen, and the place of the language that the check
# chooses in the list with the file name of its flag.
HOLDS = {"upright": (UPRIGHT_SIZE, 1, SECOND_FLAG), "sideways": ((800, 256), 0, FIRST_FLAG)}

# The least width and height of what a finger hits, in CSS pixels, by success criterion 2.5.8 of WCAG 2.2.
LEAST_TARGET = 24

# How far a finger moves to scroll, and how far from the left side of the page it does so beside the text with the
# licenses, in CSS pixels.
SCROLL_DISTANCE = 100
BESIDE_THE_TEXT = 16

# The parts of the page that the finger uses: the whole app, the open list, which covers the app, and a toast, which
# covers the page until the user closes it.
APP = "#app"
OPEN_LIST = ":popover-open"
TOAST = ".toast"

# The X of the last tab and the text with the licenses.
CLOSE_LAST_TAB = f"{LAST_TAB}.parentElement.querySelector('.close-tab')"
LICENSES_TEXT = f"{SHOWN_PAGE}.querySelector('.licenses-text')"

# The labels of the text boxes and the dropdowns on the page of the selected tab whose text is so small that Safari on
# an iPhone zooms in on them.
SMALL_BOXES = f"""(boxes => boxes.length === 0 ? ['no box'] : boxes
    .filter(box => {FONT_SIZE_OF}(box) < {UNZOOMED_TEXT_SIZE})
    .map(box => box.labels[0].textContent))(
    [...{SHOWN_PAGE}.querySelectorAll(':is(textarea, select){NOT_IN_HIDDEN}')])"""

# The function that gives what is wrong with each control of the part with the selector, once the page has scrolled to
# it as far as it must: it leaves the screen, something else takes a press on it, or it is too small. The X of a tab
# lies over the tab. A disabled control takes no press. The strip of a panel can be higher than the screen, so its title
# has to lie inside. A control can take the presses beside it too, so a small one passes when it takes them that far. An
# open description takes the presses in place of its button. It can be higher than the screen, so the first line of each
# of its paragraphs and items counts. In the end each part that scrolls is back at its place.
CONTROL_FAULTS = f"""(selector => {{
    const least = {LEAST_TARGET};
    const scrollBack = {NOTE_SCROLL_PLACES}(
        [...document.querySelectorAll('.window, .page, .docked-part, .panel-body, .pop-up')]);
    const controls = [...document.querySelector(selector).querySelectorAll('button, input, textarea, select, summary')]
        .filter({IS_VISIBLE});
    const targets = controls.flatMap(control => {{
        const description = control.closest('{LONG_DESCRIPTION}');
        const parts = [...description?.querySelectorAll('{DESCRIPTION_PARTS}') ?? []];
        return parts.length === 0 ? [[control, control, control]] : parts.map(part => [control, description, part]);
    }});
    const faults = targets.flatMap(([control, target, part]) => {{
        const firstLine = document.createRange();
        firstLine.selectNodeContents(part);
        part.scrollIntoView({{ block: part === control ? 'nearest' : 'start' }});
        const area = part === control ? control.getBoundingClientRect() : firstLine.getClientRects()[0];
        const {{ left, top, right, bottom, width, height }} = area;
        const size = target.getBoundingClientRect();
        const [middle, center] = [(left + right) / 2, (top + bottom) / 2];
        const takes = (x, y) => {{
            const hit = document.elementFromPoint(x, y);
            return target.contains(hit) || hit?.closest('.close-tab')?.previousElementSibling === control;
        }};
        const read = control.querySelector('.panel-strip-title')?.getBoundingClientRect() ?? area;
        const isInside = Math.min(read.left, read.top, innerWidth - read.right, innerHeight - read.bottom)
            > -{TOLERANCE};
        const isFree = control.disabled || takes(middle, center) && [left + width / 4, right - width / 4]
            .every(x => [top + height / 4, bottom - height / 4].every(y => takes(x, y)));
        const isLarge = Math.min(size.width, size.height) >= least || [-least / 2, least / 2]
            .every(distance => takes(middle + distance, center) && takes(middle, center + distance));
        const wrong = [[isInside, 'outside the screen'], [isFree, 'covered'], [isLarge, 'too small']]
            .filter(([isRight]) => !isRight).map(([, fault]) => fault);
        const name = control.ariaLabel ?? control.labels?.[0]?.textContent ?? control.textContent;
        return wrong.length === 0 ? [] : [`${{name}}, ${{wrong.join(' and ')}}: ${{[left, top, width, height]}}`];
    }});
    scrollBack();
    return controls.length === 0 ? ['no control'] : faults;
}})"""


# Checks under the name of the state that a finger reaches every control of the part, that the sides of the screen cut
# no text and that the browser did not zoom.
def check_controls(page, results, state, part=APP):
    page.save_screenshot(f"Phone-{state.replace(',', '')}")
    results.check_value(page, f"Controls of {state}", f"{CONTROL_FAULTS}({json.dumps(part)})", [])
    results.check_value(page, f"Texts of {state}", f"[{CUT_TEXTS}, {CUT_DROPDOWNS}, visualViewport.scale]",
        [[], [], 1])


# Taps the control of the tab strip. A window too low for the strip and the page scrolls to the page that comes, so the
# finger first scrolls it back up when the strip is out of sight. It starts below the header of a panel, which it would
# drag.
def tap_in_strip(page, control):
    if page.value(f"{AREA_IN_REACH}({control}) === null"):
        area = page.area_of(PAGE_AREA)
        start = Point(area.left + BESIDE_THE_TEXT, area.center.top)
        page.drag_by_finger(start, Point(start.left, start.top + SCROLL_DISTANCE))

    page.tap_element(control)


# Opens a tab, finds a page by the search box and opens it there, and shows the first tab again.
def check_tabs(page, results, hold):
    tap_in_strip(page, PLUS)
    check_state(page, results, f"Tab opened by a finger, {hold}", tabs=[NEW_TAB] * 2, selected=1, pages=PAGES)
    check_controls(page, results, f"the New Tab page, {hold}")
    page.tap_element(SEARCH_BOX)
    page.type_text(SEARCH)
    check_state(page, results, f"Search on a phone, {hold}", pages=[FOUND_PAGE])
    check_controls(page, results, f"the search, {hold}")
    page.tap_element(page_button(FOUND_PAGE))
    check_state(page, results, f"Page opened by a finger, {hold}", tabs=[NEW_TAB, FOUND_PAGE], selected=1)
    tap_in_strip(page, FIRST_TAB)
    check_state(page, results, f"Tab chosen by a finger, {hold}", selected=0, page_name=NEW_TAB)


# Chooses the language at the place in the list, whose flag the language button then shows.
def check_language(page, results, hold, place, flag):
    tap_in_strip(page, LANGUAGE_BUTTON)
    results.check_value(page, f"Language list on the screen, {hold}", LIST_IN_WINDOW, [True] * 4)
    check_controls(page, results, f"the language list, {hold}", OPEN_LIST)
    page.tap_element(language_row(place))
    results.check_value(page, f"Language chosen by a finger, {hold}", BUTTON_FLAG, flag)


# Opens the category with the title from the list, which first opens from its strip when the page is too small for it.
def open_category(page, results, hold, title):
    if page.value(f"{IS_VISIBLE}({strip_of(PANEL)})"):
        page.tap_element(strip_of(PANEL))
        check_controls(page, results, f"the categories, {hold}")

    page.tap_element(category_button(title))
    results.check_value(page, f"{title} opened by a finger, {hold}", CATEGORIES, categories_with(title))


# Opens the Settings page with Setup, types a bad date format there, opens the licenses, scrolls these and closes the
# last tab, which shows them.
def check_settings(page, results, hold):
    tap_in_strip(page, SETTINGS_BUTTON)
    check_state(page, results, f"Settings page opened by a finger, {hold}", page_name=SETTINGS_PAGE)
    results.check_value(page, f"Setup at first, {hold}", CATEGORIES, categories_with(SETUP))
    check_controls(page, results, f"Setup, {hold}")
    results.check_value(page, f"Boxes of Setup without a zoom, {hold}", SMALL_BOXES, [])
    check_bad_format(page, results, f"on a phone, {hold}", page.tap_element,
        lambda: check_controls(page, results, f"Setup with a warning, {hold}"))
    open_category(page, results, hold, LICENSES_CATEGORY)
    page.tap_element(LICENSES)
    results.check_value(page, f"Licenses opened by a finger, {hold}", SHOWS_LICENSES, True)
    check_controls(page, results, f"the licenses, {hold}")
    text = page.area_of(LICENSES_TEXT)
    start = Point(text.center.left, text.top + SCROLL_DISTANCE)
    page.drag_by_finger(start, Point(start.left, text.top))
    results.check_value(page, f"Licenses scrolled by a finger, {hold}", f"{LICENSES_TEXT}.scrollTop > 0", True)
    tap_in_strip(page, CLOSE_LAST_TAB)
    check_state(page, results, f"Tab closed by a finger, {hold}", tabs=[NEW_TAB, FOUND_PAGE])


# Closes the message about an error.
def check_message(page, results, hold):
    page.value(meet_error(PAGE_ERROR))
    check_state(page, results, f"Message on a phone, {hold}", toasts=[[ERROR_TITLE, PAGE_ERROR]])
    check_controls(page, results, f"the message, {hold}", TOAST)
    page.tap_element(CLOSE_TOAST)
    check_state(page, results, f"Message closed by a finger, {hold}", toasts=[])


# Checks the dropdowns of Setup and the list of the letters of a date format on an upright phone at a text size of 200
# percent. Comes last, because the page moves for a while after a change of the text size, and a tap could then miss.
def check_large_text(page, results):
    page.become_phone(*UPRIGHT_SIZE)
    tap_in_strip(page, SETTINGS_BUTTON)
    page.set_text_size(LARGE)
    results.check_value(page, "Dropdowns whole on a phone at the large text size", CUT_DROPDOWNS, [])
    check_letters(page, results, "on a phone at the large text size", NARROW_COLUMNS)


# Runs every check of this file on the page once the app runs, each time from one tab with the New Tab page on.
def check_phone(page, results):
    wait_for_start(page)

    for hold, (size, place, flag) in HOLDS.items():
        page.become_phone(*size)
        check_tabs(page, results, hold)
        check_language(page, results, hold, place, flag)
        check_settings(page, results, hold)
        check_message(page, results, hold)
        tap_in_strip(page, CLOSE_LAST_TAB)
        check_state(page, results, f"One tab left, {hold}", tabs=[NEW_TAB])

    check_large_text(page, results)
