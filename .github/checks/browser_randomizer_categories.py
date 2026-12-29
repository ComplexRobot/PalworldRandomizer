# The checks of the categories of the Randomizer Settings page in a real browser, for browser_subpath.py. They run on a
# page with one tab, open each category by the mouse and go through them by the buttons of the history and their lists.
from browser_app import NOT_IN_HIDDEN, SHOWN_PAGE, page_button, wait_for_start
from browser_category_parts import RANDOMIZER_CATEGORIES, category_button, check_category
from browser_history import BACK, FORWARD, button_of, check_open, right_click, row_at
from browser_page import NEXT_DRAWN
from browser_pages import LOW_PAGE, SCROLLED, SCROLLER, check_state, scroll_down
from cases.new_tab_page import RANDOMIZER_PAGE

# The category with which the page opens, and the others in the order of the list.
FIRST, *OTHERS = RANDOMIZER_CATEGORIES

# The pixels by which the checks scroll the second category down, other than SCROLLED for the first one.
OTHER_PLACE = 25

# Notes from now on what the browser is about to draw in each frame: the title of the category and how far down it is
# scrolled. And the different ones of these so far.
NOTE_FRAMES = f"""(() => {{
    const seen = globalThis.browserCheckFrames = new Set();
    const look = () => {{
        const title = {SHOWN_PAGE}.querySelector('.main-part h2{NOT_IN_HIDDEN}').textContent;
        seen.add(JSON.stringify([title, {SCROLLER}.scrollTop]));
        requestAnimationFrame(look);
    }};
    look();
}})()"""
FRAMES = "[...globalThis.browserCheckFrames].map(JSON.parse)"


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


# Checks in a low window that a scrolled category does not move the next one, which was not scrolled yet, and that each
# of the two is at its own place again after a click on back, on forward and in the list. A click on the one that shows
# leaves it where it is. The first frame of a category already shows it at its place.
def check_places_of_categories(page, results):
    page.set_size(height=LOW_PAGE)
    scroll_down(page)
    second = category_button(OTHERS[0])
    page.click_element(second)
    results.check_value(page, "Category of the randomizer from its top at first", f"{SCROLLER}.scrollTop", 0)
    scroll_down(page, OTHER_PLACE)
    steps = (("on back", button_of(BACK), SCROLLED), ("on forward", button_of(FORWARD), OTHER_PLACE),
        ("in the list", category_button(FIRST), SCROLLED),
        ("on the category that shows", category_button(FIRST), SCROLLED))

    for name, control, place in steps:
        page.click_element(control)
        results.check_value(page, f"Category of the randomizer at its place after a click {name}",
            f"{SCROLLER}.scrollTop", place)

    page.value(NOTE_FRAMES)
    page.click_element(second)
    page.wait_for(f"{SCROLLER}.scrollTop", OTHER_PLACE)
    page.value(NEXT_DRAWN)
    results.check_value(page, "No frame with a category of the randomizer elsewhere", FRAMES,
        [[FIRST, SCROLLED], [OTHERS[0], OTHER_PLACE]])


# Runs every check of this file on the page once the app runs.
def check_randomizer_categories(page, results):
    wait_for_start(page)
    check_list(page, results)
    check_lists_of_the_history(page, results)
    check_places_of_categories(page, results)
