# The checks that the keys scroll a category in a real browser, for browser_subpath.py. On the Settings page and on the
# Randomizer Settings page, in a low window, each key scrolls the first category right after the page opens and after a
# click on a text in it, without a ring around it. The Tab key stops at a category before its controls and shows a ring,
# also where every control is disabled. A tab keeps the place and the focus of its category.
from browser_app import IS_VISIBLE, PLUS, SCROLL_ROOM_OF, TOLERANCE, is_focused, page_button, start_with_focus
from browser_category_parts import RANDOMIZER_CATEGORIES, category_button
from browser_key_presses import press_to_next
from browser_menu import tab_at
from browser_page import PAGE_WIDTH, SHIFT, shown
from browser_pages import SCROLLED, SCROLLER
from browser_randomizer_parts import (AREA_GROUPS, CONTROLS, NO_RANDOMIZATION, PROBABILITY, click_control,
    open_category)
from browser_settings_panels import RANDOMIZER_PAGE
from cases.new_tab_page import SETTINGS_PAGE

# A height of the window that is too low for each category that the checks scroll, in CSS pixels.
LOW_HEIGHT = 400

# The selectors of a heading, of a description and of a name that is the label of no control, on each page that has one.
TEXTS = {SETTINGS_PAGE: ("h2", "p"), RANDOMIZER_PAGE: ("h2", ".setting-description", "span.setting-label")}

# Whether the category is at its top, at its end, or below its top.
TOP = f"{SCROLLER}.scrollTop === 0"
END = f"{SCROLLER}.scrollTop > 0 && {SCROLL_ROOM_OF}({SCROLLER}) - {SCROLLER}.scrollTop <= {TOLERANCE}"
BELOW_TOP = f"{SCROLLER}.scrollTop > 0"

# The keys that scroll, in an order that starts and ends at the top, each with where the category then is.
KEY_PLACES = (("ArrowDown", BELOW_TOP), ("ArrowUp", TOP), ("PageDown", BELOW_TOP), ("PageUp", TOP),
    ("Space", BELOW_TOP), ("End", END), ("Home", TOP))

# The seconds in which a key scrolls.
SCROLL_SECONDS = 3

# Where the category was at the end of its last scroll, which the page keeps from the first call of NOTE_SCROLL_END on.
SCROLL_END = "globalThis.browserCheckScrollEnd"
NOTE_SCROLL_END = f"""void ({SCROLL_END} === undefined && addEventListener('scrollend', event => {{
    if (event.target === {SCROLLER}) {{
        {SCROLL_END} = event.target.scrollTop;
    }}
}}, true), {SCROLL_END} = null)"""

# Whether the last scroll of the category has ended where the category is. Chromium can drop a key that comes before
# that, also when the category moves no more.
AT_REST = f"{SCROLL_END} === {SCROLLER}.scrollTop"

# Whether the category has the focus, and the style of the ring around it.
FOCUS_AND_RING = f"[{is_focused(SCROLLER)}, getComputedStyle({SCROLLER}).outlineStyle]"
WITHOUT_RING = [True, "none"]
WITH_RING = [True, "solid"]


# The first text in the category that shows and that the selector finds.
def text_of(selector):
    return f"[...{SCROLLER}.querySelectorAll('{selector}')].find({IS_VISIBLE})"


# Checks that the category has the focus with the ring or without one, that each key scrolls it, and that this changes
# neither the focus nor the ring.
def check_keys(page, results, state, focus=WITHOUT_RING):
    results.check_value(page, f"Focus on the category {state}", FOCUS_AND_RING, focus)
    page.value(f"{SCROLLER}.scrollTop = 0")
    page.wait_for(TOP, True)
    wrong = []

    for key, place in KEY_PLACES:
        page.value(NOTE_SCROLL_END)
        page.press_key(key)

        if not page.waits_for(f"{place} && {AT_REST}", True, SCROLL_SECONDS):
            wrong.append(f"{key} leaves it at {page.value(f'{SCROLLER}.scrollTop')}")

    results.check(f"Category scrolled by each key {state}", not wrong, f"wrong ones: {wrong}")
    results.check_value(page, f"Focus on the category after the keys {state}", FOCUS_AND_RING, focus)


# Opens the page in a new tab, and checks the keys then and after a click on each kind of text.
def check_texts(page, results, title):
    page.click_element(PLUS)
    page.click_element(shown(page, page_button(title)))
    check_keys(page, results, f"after {title} opens")

    for selector in TEXTS[title]:
        page.value(f"{SCROLLER}.closest('.page').querySelector('.category').focus()")
        page.click_element(shown(page, text_of(selector)))
        check_keys(page, results, f"after a click on {selector} of {title}")


# Goes with the Tab key from the last category of the list to the open one, checks the keys there, and goes back.
def check_tab_stop(page, results, state):
    *_, last = RANDOMIZER_CATEGORIES
    page.value(f"{category_button(last)}.focus()")
    press_to_next(page, "Tab")
    check_keys(page, results, f"after the Tab key {state}", WITH_RING)
    press_to_next(page, "Tab", SHIFT)
    results.check_value(page, f"List reached from the category by Shift+Tab {state}",
        is_focused(category_button(last)), True)


# Checks the stop of the Tab key at a category with enabled controls and at one without any. A click on a category
# leaves the focus in the list, and a click on a text takes the ring of the Tab key away.
def check_stops(page, results):
    check_tab_stop(page, results, "beside enabled controls")
    press_to_next(page, "Tab")
    page.click_element(shown(page, text_of("h2")))
    results.check_value(page, "Ring taken away by a click", FOCUS_AND_RING, WITHOUT_RING)
    open_category(page, AREA_GROUPS, page.click_element)
    click_control(page, NO_RANDOMIZATION, True)
    open_category(page, PROBABILITY, page.click_element)
    results.check_value(page, "Focus in the list after a click on a category", is_focused(category_button(PROBABILITY)),
        True)
    results.check_value(page, f"No enabled control in {PROBABILITY}",
        f"{CONTROLS}.filter(control => !control.disabled).length", 0)
    check_tab_stop(page, results, "beside disabled controls alone")
    page.save_screenshot("Category-by-keyboard")


# Checks that the category has its place and the focus again after a look at another tab.
def check_kept_place(page, results):
    page.click_element(shown(page, text_of("h2")))
    page.value(f"{SCROLLER}.scrollTop = {SCROLLED}")
    page.wait_for(f"{SCROLLER}.scrollTop", SCROLLED)
    page.click_element(tab_at(0))
    page.click_element(tab_at(2))
    results.check_value(page, "Place and focus of a category after another tab",
        f"[{SCROLLER}.scrollTop, ...{FOCUS_AND_RING}]", [SCROLLED, *WITHOUT_RING])


# Runs every check of this file on the page once the app runs.
def check_category_keys(page, results):
    start_with_focus(page)
    page.set_size(PAGE_WIDTH, LOW_HEIGHT)
    check_texts(page, results, SETTINGS_PAGE)
    check_texts(page, results, RANDOMIZER_PAGE)
    check_stops(page, results)
    check_kept_place(page, results)
