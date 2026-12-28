# The checks of the categories of the Randomizer Settings page in a real browser, for browser_subpath.py. They run on a
# page with one tab, open each category by the mouse and go through them by the buttons of the history and their lists.
from browser_app import SHOWN_PAGE, page_button, wait_for_start
from browser_category_parts import RANDOMIZER_CATEGORIES, category_button, check_category
from browser_history import BACK, FORWARD, button_of, check_open, right_click, row_at
from browser_pages import SCROLLED, SCROLLER, check_state
from browser_settings_panels import RANDOMIZER_PAGE

# The category with which the page opens, and the others in the order of the list.
FIRST, *OTHERS = RANDOMIZER_CATEGORIES

# Makes the main part of the page higher than any window, because the categories have few contents so far.
MAKE_HIGH = f"{SHOWN_PAGE}.querySelector('.main-part').style.minHeight = '5000px'"


# Opens the page, which shows the first category, and then each other category by a click in the list. All of them open
# in the one tab.
def check_list(page, results):
    page.click_element(page_button(RANDOMIZER_PAGE))
    check_category(page, results, f"Page opened with {FIRST}", FIRST)

    for title in OTHERS:
        page.click_element(category_button(title))
        check_category(page, results, f"{title} opened by a click", title)

    check_state(page, results, "Categories opened in the one tab", tabs=[RANDOMIZER_PAGE], selected=0)
    page.save_screenshot("Category-of-the-randomizer")


# Checks after check_list the names in the lists of both buttons. Goes to the first category by the list of back, to the
# next one by a click on forward, and back again.
def check_lists_of_the_history(page, results):
    behind = [*reversed(OTHERS[:-1]), FIRST]
    right_click(page, BACK)
    check_open(page, results, "Categories in the back list", BACK, behind)
    page.click_element(row_at(len(behind) - 1))
    check_category(page, results, f"{FIRST} chosen in the back list", FIRST)
    right_click(page, FORWARD)
    check_open(page, results, "Categories in the forward list", FORWARD, OTHERS)
    page.press_key("Escape")

    for button, title in ((FORWARD, OTHERS[0]), (BACK, FIRST)):
        page.click_element(button_of(button))
        check_category(page, results, f"{title} after a click on {button}", title)


# Checks that a category opened from the list and one after a click on back each show from the top.
def check_tops(page, results):
    page.value(MAKE_HIGH)

    for name, control in (("a click in the list", category_button(OTHERS[0])), ("a click on back", button_of(BACK))):
        page.value(f"{SCROLLER}.scrollTop = {SCROLLED}")
        page.wait_for(f"{SCROLLER}.scrollTop", SCROLLED)
        page.click_element(control)
        results.check_value(page, f"Category of the randomizer from its top after {name}", f"{SCROLLER}.scrollTop", 0)


# Runs every check of this file on the page once the app runs.
def check_randomizer_categories(page, results):
    wait_for_start(page)
    check_list(page, results)
    check_lists_of_the_history(page, results)
    check_tops(page, results)
