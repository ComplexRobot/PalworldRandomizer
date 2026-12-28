# The checks of double-clicks and double taps in a real browser, for browser_subpath.py. The second click or tap lands
# on what the first one has put under the pointer: on another category, or on a setting on a phone, where the list of
# the categories covers the page. It opens nothing and changes no setting. Two quick clicks or taps on two places both
# count.
from itertools import product

from browser_app import IS_VISIBLE, PLUS, is_focused, page_button, wait_for_start
from browser_category_parts import (CATEGORIES, DROPDOWN, LICENSES_CATEGORY, SETUP, categories_with,
    category_button, check_category)
from browser_history import BACK, check_open, right_click
from browser_page import AREA_IN_REACH, shown
from browser_pages import SCROLLER
from browser_panel_parts import hide_button, open_in_new_tab, strip_of
from browser_randomizer_parts import (CONTROLS, COUNTS, LEVELS, NAME_OF, PROBABILITY, RANDOMIZE, SPAWNS, SWITCH_ROLE,
    control_of, value_of)
from browser_text_size import LARGER_PHONE
from cases.border_cases import PANEL
from cases.new_tab_page import RANDOMIZER_PAGE, SETTINGS_PAGE
from driver.point import Point

# How far from the left side of the page of the phone a finger taps a category, and how far below the top of the strip
# of the list it taps the strip, where a category then comes under it, in CSS pixels.
FINGER_LEFT = 100
STRIP_DEPTH = 82

# The seconds between two clicks and between two taps.
CLICK_SECONDS = 0.12
TAP_SECONDS = (0.12, 0.25)

# How far from the left side of the button of a page the mouse clicks it, in CSS pixels. A list of categories then comes
# under the mouse.
BUTTON_DEPTH = 20

# How far apart two places of a finger are at least, in CSS pixels.
APART = 40

# All that the app has saved in the browser.
STORED = "JSON.stringify(Object.entries(localStorage).sort())"

# The names of the switches of the category that a finger can tap now.
SWITCHES = (f"{CONTROLS}.filter(control => control.role === '{SWITCH_ROLE}' && !control.disabled"
    f" && {AREA_IN_REACH}(control) !== null).map({NAME_OF})")

# The category with which each page opens, and another one of the page.
PAGE_CATEGORIES = {SETTINGS_PAGE: (SETUP, LICENSES_CATEGORY), RANDOMIZER_PAGE: (RANDOMIZE, SPAWNS)}


# Checks under the name that the category alone shows and that the app has stored nothing since.
def check_untouched(page, results, name, category, stored):
    check_category(page, results, name, category)
    results.check_value(page, f"{name}, nothing saved", STORED, stored)


# Double-clicks the page with the title in a new tab, and then each other category of the list that is given.
def check_double_clicks(page, results, title, others):
    first, _ = PAGE_CATEGORIES[title]
    stored = page.value(STORED)

    for other in others:
        page.click_element(PLUS)
        button = page.area_of(page_button(title))
        page.double_click(Point(button.left + BUTTON_DEPTH, button.center.top), CLICK_SECONDS)
        check_untouched(page, results, f"{title} opened by a double-click before {other}", first, stored)
        page.double_click(page.area_of(category_button(other)).center, CLICK_SECONDS)
        check_untouched(page, results, f"{other} opened by a double-click", other, stored)
        results.check_value(page, f"Focus on {other} after a double-click", is_focused(category_button(other)), True)
        right_click(page, BACK)
        check_open(page, results, f"One category behind {other} after a double-click", BACK, [first])
        page.press_key("Escape")


# Clicks two categories one right after the other in a new tab, which opens both.
def check_two_clicks(page, results):
    open_in_new_tab(page, RANDOMIZER_PAGE)
    page.click(page.area_of(category_button(LEVELS)).center)
    page.click(page.area_of(category_button(COUNTS)).center)
    check_category(page, results, "Second one of two quick clicks", COUNTS)
    right_click(page, BACK)
    check_open(page, results, "Both of two quick clicks", BACK, [LEVELS, RANDOMIZE])
    page.press_key("Escape")


# The point at which the finger taps the category in the open list.
def finger_on(page, category):
    return Point(FINGER_LEFT, page.area_of(category_button(category)).center.top)


# Double-taps the strip of the list, and checks that the list then covers the page, still marks the category and has
# saved nothing.
def open_list(page, results, category, state, seconds, stored):
    strip = page.area_of(strip_of(PANEL))
    place = Point(strip.center.left, strip.top + STRIP_DEPTH)
    page.tap_twice(place, place, seconds)
    name = f"List opened over {category} by a double tap {state}"
    results.check_value(page, name, f"{IS_VISIBLE}({hide_button(PANEL)})", True)
    marks, _ = categories_with(category)
    results.check_value(page, f"{name}, same category", CATEGORIES, [marks, []])
    results.check_value(page, f"{name}, nothing saved", STORED, stored)


# Double-taps the page in a new tab, the strip of the list there and each of the categories, the first one last.
def check_double_taps(page, results, title, seconds):
    stored = page.value(STORED)
    first, other = PAGE_CATEGORIES[title]
    state = f"with {seconds} seconds between, on {title}"
    page.tap_element(PLUS)
    button = page.area_of(shown(page, page_button(title))).center
    page.tap_twice(button, button, seconds)
    check_untouched(page, results, f"Page opened by a double tap {state}", first, stored)

    for before, category in ((first, other), (other, first)):
        open_list(page, results, before, state, seconds, stored)
        place = finger_on(page, category)
        page.tap_twice(place, place, seconds)
        check_untouched(page, results, f"{category} opened by a double tap {state}", category, stored)

    if title == SETTINGS_PAGE:
        results.check_value(page, f"Dropdown left alone by a double tap {state}", is_focused(DROPDOWN), False)


# Opens the list of the categories by a finger, and returns the point at which the finger taps the category in it.
def place_in_opened_list(page, category):
    page.tap_element(strip_of(PANEL))
    page.wait_for(f"{IS_VISIBLE}({category_button(category)})", True)
    return finger_on(page, category)


# Taps a category and right after that a switch in it that lies elsewhere, which turns the switch.
def check_two_taps(page, results):
    page.tap_element(PLUS)
    page.tap_element(page_button(RANDOMIZER_PAGE))
    place = place_in_opened_list(page, SPAWNS)
    page.tap(place)
    page.wait_for(f"{SWITCHES}.length > 0", True)
    points = {name: page.area_of(control_of(name)).center for name in page.value(SWITCHES)}
    name, point = next((name, point) for name, point in points.items() if abs(point.top - place.top) > APART)
    was_on = page.value(value_of(name))
    page.tap(place_in_opened_list(page, PROBABILITY))
    page.wait_for(f"{IS_VISIBLE}({SCROLLER})", True)
    page.tap_twice(place_in_opened_list(page, SPAWNS), point, min(TAP_SECONDS))
    check_category(page, results, "Category opened by the first of two quick taps", SPAWNS)
    results.check_value(page, f"{name} turned by the second of two quick taps", value_of(name), not was_on)


# Runs the checks of the mouse on the page once the app runs. On the Settings page, the second click lands on Setup.
def check_double_click(page, results):
    wait_for_start(page)
    check_double_clicks(page, results, RANDOMIZER_PAGE, (SPAWNS, LEVELS, PROBABILITY))
    check_double_clicks(page, results, SETTINGS_PAGE, (LICENSES_CATEGORY,))
    check_two_clicks(page, results)


# Runs the checks of a finger on a phone on the page once the app runs.
def check_double_tap(page, results):
    wait_for_start(page)
    page.become_phone(*LARGER_PHONE)

    for title, seconds in product(PAGE_CATEGORIES, TAP_SECONDS):
        check_double_taps(page, results, title, seconds)

    page.save_screenshot("Phone-after-double-taps")
    check_two_taps(page, results)
