# The checks that the keys scroll the main part of a page with categories in a real browser, for browser_subpath.py. On
# the Settings page and on the Randomizer Settings page, in a low window, each key scrolls the main part right after the
# page opens and after a click on a text in it, without a ring around it. The Tab key stops at the main part before the
# controls in it and shows a ring, also where every control is disabled. A tab keeps the place and the focus of its main
# part.
from browser_app import APP_RING, IS_AT_END, IS_AT_TOP, IS_VISIBLE, focus_and_ring, is_focused, start_with_focus
from browser_category_parts import RANDOMIZER_CATEGORIES, SETUP, category_button
from browser_key_presses import press_to_next
from browser_menu import tab_at
from browser_page import SHIFT, shown
from browser_pages import LOW_PAGE, SCROLLED, SCROLLER, scroll_down
from browser_panel_parts import open_in_new_tab
from browser_randomizer_parts import (ADDITIONAL, AREA_GROUPS, CONTROLS, NO_RANDOMIZATION, PROBABILITY, click_control,
    open_category)
from cases.new_tab_page import RANDOMIZER_PAGE, SETTINGS_PAGE

# A category of each page, with the selectors of a heading, of a description and of a name that is the label of no
# control, as far as the category has one.
TEXTS = {SETTINGS_PAGE: (SETUP, ("h2", "p")),
    RANDOMIZER_PAGE: (ADDITIONAL, ("h2", ".setting-description", "span.setting-label"))}

# Whether the main part is at its top, at its end, or below its top.
TOP = f"{IS_AT_TOP}({SCROLLER})"
END = f"{IS_AT_END}({SCROLLER})"
BELOW_TOP = f"{SCROLLER}.scrollTop > 0"

# The keys that scroll, in an order that starts and ends at the top, each with where the main part then is.
KEY_PLACES = (("ArrowDown", BELOW_TOP), ("ArrowUp", TOP), ("PageDown", BELOW_TOP), ("PageUp", TOP),
    ("Space", BELOW_TOP), ("End", END), ("Home", TOP))

# The seconds in which a key scrolls.
SCROLL_SECONDS = 3

# Where the main part was at the end of its last scroll, which the page keeps from the first call of NOTE_SCROLL_END on.
SCROLL_END = "globalThis.browserCheckScrollEnd"
NOTE_SCROLL_END = f"""void ({SCROLL_END} === undefined && addEventListener('scrollend', event => {{
    if (event.target === {SCROLLER}) {{
        {SCROLL_END} = event.target.scrollTop;
    }}
}}, true), {SCROLL_END} = null)"""

# Whether the last scroll of the main part has ended where the main part is. Chromium can drop a key that comes before
# that, also when the main part moves no more.
AT_REST = f"{SCROLL_END} === {SCROLLER}.scrollTop"

# Whether the main part has the focus and the style of the ring around it, and what that gives for the focus without a
# ring and with one.
FOCUS_AND_RING = focus_and_ring(SCROLLER)
WITHOUT_RING = [True, "none"]
WITH_RING = [True, APP_RING]


# The first text in the main part that shows and that the selector finds.
def text_of(selector):
    return f"[...{SCROLLER}.querySelectorAll('{selector}')].find({IS_VISIBLE})"


# Checks that the main part has the focus with the ring or without one, that each key scrolls it, and that this changes
# neither the focus nor the ring.
def check_keys(page, results, state, focus=WITHOUT_RING):
    results.check_value(page, f"Focus on the main part {state}", FOCUS_AND_RING, focus)
    page.value(f"{SCROLLER}.scrollTop = 0")
    page.wait_for(TOP, True)
    wrong = []

    for key, place in KEY_PLACES:
        page.value(NOTE_SCROLL_END)
        page.press_key(key)

        if not page.waits_for(f"{place} && {AT_REST}", True, SCROLL_SECONDS):
            wrong.append(f"{key} leaves it at {page.value(f'{SCROLLER}.scrollTop')}")

    results.check(f"Main part scrolled by each key {state}", not wrong, f"wrong ones: {wrong}")
    results.check_value(page, f"Focus on the main part after the keys {state}", FOCUS_AND_RING, focus)


# Opens the page in a new tab, and checks the keys then and after a click on each kind of text of its category.
def check_texts(page, results, title):
    category, selectors = TEXTS[title]
    open_in_new_tab(page, title)
    check_keys(page, results, f"after {title} opens")
    open_category(page, category, page.click_element)

    for selector in selectors:
        page.value(f"{SCROLLER}.closest('.page').querySelector('.category').focus()")
        page.click_element(shown(page, text_of(selector)))
        check_keys(page, results, f"after a click on {selector} of {title}")


# Goes with the Tab key from the last category of the list to the main part, checks the keys there, and goes back.
def check_tab_stop(page, results, state):
    *_, last = RANDOMIZER_CATEGORIES
    page.value(f"{category_button(last)}.focus()")
    press_to_next(page, "Tab")
    check_keys(page, results, f"after the Tab key {state}", WITH_RING)
    press_to_next(page, "Tab", SHIFT)
    results.check_value(page, f"List reached from the main part by Shift+Tab {state}",
        is_focused(category_button(last)), True)


# Checks the stop of the Tab key at a main part with enabled controls and at one without any. A click on a category in
# the list leaves the focus there, and a click on a text takes the ring of the Tab key away.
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


# Checks that the main part has its place and the focus again after a look at another tab.
def check_kept_place(page, results):
    page.click_element(shown(page, text_of("h2")))
    scroll_down(page)
    page.click_element(tab_at(0))
    page.click_element(tab_at(2))
    results.check_value(page, "Place and focus of the main part after another tab",
        f"[{SCROLLER}.scrollTop, ...{FOCUS_AND_RING}]", [SCROLLED, *WITHOUT_RING])


# Runs every check of this file on the page once the app runs.
def check_category_keys(page, results):
    start_with_focus(page)
    page.set_size(height=LOW_PAGE)
    check_texts(page, results, SETTINGS_PAGE)
    check_texts(page, results, RANDOMIZER_PAGE)
    check_stops(page, results)
    check_kept_place(page, results)
