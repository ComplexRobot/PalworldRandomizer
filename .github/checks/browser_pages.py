# The checks of the New Tab page, the title of the window, the title row and the toasts in a real browser, for
# browser_subpath.py. They run on a started page with one tab whose title CHANGE_TITLE changed before the start, click
# and type with the real mouse and keyboard of the browser and read what it draws.
import json
import time
from xml.etree import ElementTree

# The file of the build that gives the version of the app.
BUILD_SETTINGS = "Directory.Build.props"

# The seconds to wait for the page to show a state, and between two looks.
STATE_SECONDS = 10
POLL_SECONDS = 0.25

# The titles of the New Tab page and of the pages that it offers, in their order, and a search with the page it finds.
NEW_TAB = "New Tab"
PAGES = ["Pal Spawn Randomizer Settings", "Pal Spawn Randomizer Generate", "Pal Spawn Editor", "Settings"]
SEARCH = "edit"
FOUND_PAGE = "Pal Spawn Editor"
UNKNOWN_SEARCH = "no such page"

# The title of the window, and a script that gives each document another one before the app starts, so that only the app
# can bring the title of the window back.
WINDOW_TITLE = "Palworld Randomizer"
CHANGE_TITLE = """new MutationObserver((_, observer) => {
    if (document.title !== '') {
        observer.disconnect();
        document.title = 'Title before the start';
    }
}).observe(document, { childList: true, subtree: true });"""

# The title of the toast of an error, and the messages of the errors that the checks make the page meet.
ERROR_TITLE = "Something went wrong"
FIRST_ERROR = "The first error of the browser check."
SECOND_ERROR = "The second error of the browser check."

# The elements that the checks click.
SEARCH_BOX = "[...document.querySelectorAll('.search-box')].find(box => box.getClientRects().length > 0)"
PAGE_BUTTON = "[...document.querySelectorAll('.page-button')].find(button => button.getClientRects().length > 0)"
PLUS = "document.querySelector('[role=\"tablist\"]').lastElementChild"
FIRST_TAB = "document.querySelector('[role=\"tab\"]')"
FIRST_CLOSE = "document.querySelector('.toast .close-toast')"

# What the page draws: the title of the window, the titles of the tabs and the place of the selected one, the texts of
# the title row and whether it lies below the strip, the titles of the page buttons and how many have their description
# below the title, whether the text for a search without a match shows, the title of an opened page, how many history
# buttons show, and the title and the text of each toast with how many of them lie over the page. Leaves out what the
# pages of other tabs hold.
STATE = """(() => {
    const shown = selector => [...document.querySelectorAll(selector)].filter(part => part.getClientRects().length > 0);
    const textsOf = selector => shown(selector).map(part => part.textContent);
    const areaOf = part => part.getBoundingClientRect();
    const isBelow = (lower, upper) => areaOf(lower).height > 0 && areaOf(upper).height > 0
        && areaOf(lower).top >= areaOf(upper).bottom;
    const [row] = shown('.title-row');
    const [strip] = shown('.tab-strip');
    const page = areaOf(shown('.page-area')[0]);
    return {
        window_title: document.title,
        tabs: textsOf('[role="tab"] .tab-title'),
        selected: shown('[role="tab"]').findIndex(tab => tab.ariaSelected === 'true'),
        title_row: [...row.children].slice(1).map(part => part.textContent),
        row_below_strip: isBelow(row, strip),
        pages: textsOf('.page-button-title'),
        described: shown('.page-button').filter(button => isBelow(button.querySelector('.page-button-description'),
            button.querySelector('.page-button-title'))).length,
        no_match: shown('.no-matching-pages').some(text => areaOf(text).height > 0),
        opened: textsOf('.page-title'),
        history_buttons: shown('.history-buttons button').length,
        toasts: shown('.toast').map(toast => ['.toast-title', '.toast-text']
            .map(part => toast.querySelector(part).textContent)),
        toasts_over_page: shown('.toast').map(areaOf).filter(toast => toast.left >= page.left
            && toast.right <= page.right && toast.top >= page.top && toast.bottom <= page.bottom).length,
    };
})()"""


# Makes the page meet an error with the message that no script handled, which Chromium does not log.
def meet_error(message):
    return f"dispatchEvent(new ErrorEvent('error', {{ error: new Error({json.dumps(message)}) }}))"


# Checks under the name that the page shows each value of the expected ones, by their names in STATE, in time.
def check_state(page, results, name, **expected):
    deadline = time.monotonic() + STATE_SECONDS

    while True:
        state = page.value(STATE)
        passed = all(state[key] == value for key, value in expected.items())

        if passed or time.monotonic() >= deadline:
            break

        time.sleep(POLL_SECONDS)

    results.check(name, passed, f"the page shows {json.dumps(state)}, expected {json.dumps(expected)}")


# Checks the New Tab page: its buttons, a search that finds a page, one that finds none and an empty one.
def check_new_tab_page(page, results):
    check_state(page, results, "Page buttons with the description below the title", tabs=[NEW_TAB], pages=PAGES,
        described=len(PAGES), no_match=False, history_buttons=0)
    check_state(page, results, "Window title from the app", window_title=WINDOW_TITLE, pages=PAGES)
    page.save_screenshot("New-Tab-page")
    page.click_element(SEARCH_BOX, STATE_SECONDS)
    page.send("Input.insertText", {"text": UNKNOWN_SEARCH})
    check_state(page, results, "Search that no page matches", pages=[], no_match=True)
    page.value(f"{SEARCH_BOX}.select()")
    page.send("Input.insertText", {"text": SEARCH})
    check_state(page, results, "Search that finds a page", pages=[FOUND_PAGE], no_match=False)


# Checks that a click on the button of the found page opens the page in the same tab, and that the title row follows the
# selected tab.
def check_opened_page(page, results):
    row_end = [ElementTree.parse(BUILD_SETTINGS).findtext(".//Version"), "Browser"]
    page.click_element(PAGE_BUTTON, STATE_SECONDS)
    check_state(page, results, "Page opened in the same tab", tabs=[FOUND_PAGE], selected=0, opened=[FOUND_PAGE],
        pages=[], title_row=[FOUND_PAGE, *row_end], history_buttons=0)
    check_state(page, results, "Window title with an opened page", window_title=WINDOW_TITLE, opened=[FOUND_PAGE])
    page.click_element(PLUS, STATE_SECONDS)
    check_state(page, results, "Title row of a new tab", tabs=[FOUND_PAGE, NEW_TAB], selected=1, opened=[], pages=PAGES,
        title_row=[NEW_TAB, *row_end], row_below_strip=True)
    page.click_element(FIRST_TAB, STATE_SECONDS)
    check_state(page, results, "Title row of the clicked tab", selected=0, opened=[FOUND_PAGE],
        title_row=[FOUND_PAGE, *row_end], row_below_strip=True)


# Checks that each error of the page shows a toast over the page, and that the X of the first one closes it alone.
def check_toasts(page, results):
    page.value(meet_error(FIRST_ERROR))
    page.value(meet_error(SECOND_ERROR))
    check_state(page, results, "Toasts over the page",
        toasts=[[ERROR_TITLE, FIRST_ERROR], [ERROR_TITLE, SECOND_ERROR]], toasts_over_page=2)
    page.save_screenshot("Toasts")
    page.click_element(FIRST_CLOSE, STATE_SECONDS)
    check_state(page, results, "Toast closed by its X", toasts=[[ERROR_TITLE, SECOND_ERROR]], toasts_over_page=1)


# Runs every check of this file on the started page.
def check_pages(page, results):
    check_new_tab_page(page, results)
    check_opened_page(page, results)
    check_toasts(page, results)
