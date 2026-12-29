# The checks of the categories of the Settings page and of the dropdown of the language in a real browser, for
# browser_subpath.py. They run on a page with one tab, use the list by the real mouse and keyboard of the browser, and
# visit both categories in the least window of the desktop app with a text size of 200 percent and in a contrast theme.
from browser_app import APP_RING, focus_and_ring, start_with_focus
from browser_category_parts import (CUT_DROPDOWNS, DROPDOWN, LICENSES_CATEGORY, SETUP, category_button,
    check_category)
from browser_dates import (NARROW_COLUMNS, USUAL_COLUMNS, check_bad_format, check_examples_in_contrast_theme,
    check_letters)
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_history import BACK, FORWARD, button_of, check_open, right_click
from browser_language_list import LANGUAGE_BUTTON, language_row
from browser_languages import BUTTON_FLAG, FIRST_FLAG, SECOND_FLAG
from browser_page import SHIFT, shown
from browser_pages import LICENSES, LOW_PAGE, SCROLLED, SCROLLER, SHOWS_LICENSES, scroll_down
from browser_panel_parts import strip_of
from browser_panels import check_reach
from browser_phone import LICENSES_TEXT
from browser_strip_layout import SETTINGS_BUTTON
from browser_text_size import LARGE, STANDARD
from cases.border_cases import PANEL
from desktop.least_window import LEAST_SIZE

# The class and the text of the control with the focus, and the style of its ring: APP_RING, or that of the browser on
# the name of the licenses.
FOCUS = """(focused => [focused.className, focused.textContent, getComputedStyle(focused).outlineStyle])(
    document.activeElement)"""
BROWSER_RING = "auto"

# The language in the dropdown with the flag on the language button, for the first and the second language.
LANGUAGES = f"[{DROPDOWN}.value, {BUTTON_FLAG}]"
FIRST_LANGUAGE = ["en", FIRST_FLAG]
SECOND_LANGUAGE = ["es-ES", SECOND_FLAG]

# The pixels by which the check scrolls the text of the licenses down. And whether the licenses show their text, how far
# their category is scrolled down, and how far their text is.
TEXT_SCROLLED = 300
LICENSES_PLACE = f"[{SHOWS_LICENSES}, {SCROLLER}.scrollTop, {LICENSES_TEXT}?.scrollTop]"

# Whether each category has a line at its start, by which a contrast theme tells the current one.
START_LINES = """[...document.querySelectorAll('.category')]
    .map(category => Number.parseFloat(getComputedStyle(category).borderInlineStartWidth) > 0)"""


# Opens the Settings page, checks the section about dates there, goes to the licenses by the list, and back and forward
# by the buttons of the history.
def check_mouse(page, results):
    page.click_element(SETTINGS_BUTTON)
    check_category(page, results, "Settings page opened with Setup", SETUP)
    page.save_screenshot("Setup")
    check_letters(page, results, "at the usual width", USUAL_COLUMNS)
    check_examples_in_contrast_theme(page, results)
    page.click_element(category_button(LICENSES_CATEGORY))
    check_category(page, results, "Category opened by a click", LICENSES_CATEGORY)
    page.click_element(button_of(BACK))
    check_category(page, results, "Category before after a click on back", SETUP)
    page.click_element(button_of(FORWARD))
    check_category(page, results, "Category after a click on forward", LICENSES_CATEGORY)
    right_click(page, BACK)
    check_open(page, results, "Category named in the back list", BACK, [SETUP])
    page.press_key("Escape")


# Opens the licenses and scrolls their category and their text down. Checks that a click on the category in the list
# leaves both where they are, and that both are there again and the licenses open after a look at Setup, which shows
# from its top.
def check_layout(page, results):
    page.click_element(LICENSES)
    page.wait_for(SHOWS_LICENSES, True)
    page.set_size(height=LOW_PAGE)
    page.value(f"{LICENSES_TEXT}.scrollTop = {TEXT_SCROLLED}")
    scroll_down(page)
    page.click_element(category_button(LICENSES_CATEGORY))
    results.check_value(page, "Licenses where they were after a click on their category", LICENSES_PLACE,
        [True, SCROLLED, TEXT_SCROLLED])
    page.click_element(category_button(SETUP))
    results.check_value(page, "Setup from its top beside the scrolled licenses", f"{SCROLLER}.scrollTop", 0)
    page.click_element(category_button(LICENSES_CATEGORY))
    results.check_value(page, "Licenses open and where they were after a look at Setup", LICENSES_PLACE,
        [True, SCROLLED, TEXT_SCROLLED])
    page.set_size()


# Goes from a text box, which the mouse gave the focus, to the list with the keyboard alone, opens Setup there and
# changes the language in the dropdown. Each control on the way shows a ring.
def check_keyboard(page, results):
    page.click_element(LICENSES_TEXT)
    page.press_key("Tab", SHIFT)
    results.check_value(page, f"Focus on section {LICENSES_CATEGORY} by Shift+Tab", FOCUS,
        ["", LICENSES_CATEGORY, BROWSER_RING])
    page.press_key("Tab", SHIFT)
    results.check_value(page, "Focus on the main part by Shift+Tab", focus_and_ring(SCROLLER), [True, APP_RING])

    for category in (LICENSES_CATEGORY, SETUP):
        page.press_key("Tab", SHIFT)
        results.check_value(page, f"Focus on category {category} by Shift+Tab", FOCUS, ["category", category, APP_RING])

    page.press_key("Enter")
    check_category(page, results, "Category opened by Enter", SETUP)
    results.check_value(page, "Focus kept in the list", FOCUS, ["category", SETUP, APP_RING])

    for _ in (LICENSES_CATEGORY, SCROLLER, DROPDOWN):
        page.press_key("Tab")

    results.check_value(page, "Dropdown reached by Tab", focus_and_ring(DROPDOWN), [True, APP_RING])
    results.check_value(page, "First language in the dropdown and on the button", LANGUAGES, FIRST_LANGUAGE)
    page.press_key("ArrowDown")
    results.check_value(page, "Language chosen in the dropdown", LANGUAGES, SECOND_LANGUAGE)
    page.click_element(LANGUAGE_BUTTON)
    page.click_element(language_row(0))
    results.check_value(page, "Language chosen by the button", LANGUAGES, FIRST_LANGUAGE)


# Checks both categories, a warning in Setup and their list in the least window of the desktop app at the large text
# size. The licenses are closed for that, because their open text is higher than this window.
def check_least_window(page, results):
    show_window(page, DRAWN_BUTTONS)
    page.set_text_size(LARGE)
    page.set_size(*LEAST_SIZE)
    check_reach(page, results, "of Setup in the least window")
    results.check_value(page, "Dropdowns whole in the least window", CUT_DROPDOWNS, [])
    check_letters(page, results, "in the least window", NARROW_COLUMNS)
    check_bad_format(page, results, "in the least window", page.click_element,
        lambda: check_reach(page, results, "of Setup with a warning in the least window"))
    page.click_element(shown(page, strip_of(PANEL)))
    check_reach(page, results, "of the categories in the least window")
    check_contrast_theme(page, results)
    page.click_element(shown(page, category_button(LICENSES_CATEGORY)))
    check_category(page, results, "Category opened in the least window", LICENSES_CATEGORY)
    page.click_element(shown(page, LICENSES))
    page.wait_for(f"{LICENSES}.parentElement.open", False)
    check_reach(page, results, "of the licenses in the least window")


# Checks that a contrast theme gives the current category alone a line.
def check_contrast_theme(page, results):
    page.emulate_contrast_theme(True)
    page.save_screenshot("Categories-in-contrast-theme")
    results.check_value(page, "Current category in a contrast theme", START_LINES, [True, False])
    page.emulate_contrast_theme(False)


# Runs every check of this file on the page once the app runs.
def check_categories(page, results):
    start_with_focus(page)
    check_mouse(page, results)
    check_layout(page, results)
    check_keyboard(page, results)
    check_least_window(page, results)
    page.set_text_size(STANDARD)
    page.set_size()
