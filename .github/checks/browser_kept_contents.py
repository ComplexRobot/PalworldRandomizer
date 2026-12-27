# The checks that a page keeps what the user did in it while another tab is selected, for browser_subpath.py: the typed
# text, the selected text, the scroll position of a box inside the page and the focus. The page is that of
# reporting_server, whose report script brings the box with a text box into it.
import json
from dataclasses import replace

from browser_app import PLUS, start_with_focus
from browser_page import EMPTY_PAGE, SHIFT
from browser_pages import FIRST_TAB
from cases.contents_state import ContentsState
from cases.page_cases import CONTENTS, PAGE, SELECTED_WORD, TYPED_WORDS

# How far the wheel scrolls the box, in CSS pixels.
WHEEL_PIXELS = 300

# The state of the contents once the user typed, selected and scrolled.
USED = ContentsState(True, TYPED_WORDS, SELECTED_WORD, 0, WHEEL_PIXELS, CONTENTS)


# The text box of the contents of the name.
def text_box(contents_name):
    return f"document.querySelector('[aria-label={json.dumps(contents_name)}]')"


# Checks under the name that the contents, by default those of CONTENTS, are in the state USED, while the focus is on
# the element with the label focused, or anywhere for None.
def check_used(contents, results, name, contents_name=CONTENTS, focused=CONTENTS):
    state = contents.read(contents_name)
    expected = replace(USED, focused=state.focused if focused is None else focused)
    results.check(name, state == expected, f"the contents are {state}, expected {expected}")


# Puts contents of the name into the element that the selector finds, and brings them into the state USED.
def fill(contents, page, selector, contents_name):
    contents.put(selector, contents_name)
    box = text_box(contents_name)
    page.click_element(box)
    page.type_text(TYPED_WORDS)

    for _ in SELECTED_WORD:
        page.press_key("ArrowLeft", SHIFT)

    page.turn_wheel(page.area_of(box).center, WHEEL_PIXELS)
    page.wait_for(f"{box}.parentElement.scrollTop", WHEEL_PIXELS)


# Fills the page of the selected tab, the only one that shows.
def fill_page(contents, page):
    fill(contents, page, PAGE, CONTENTS)


# Saves a screenshot under the name and leaves the app at the end of a case with contents, because the next one needs
# the only page that carries out the orders of the server.
def leave_app(page, name):
    page.save_screenshot(name)
    page.open(EMPTY_PAGE)
    page.wait_for("location.href", EMPTY_PAGE)


# Runs every check of this file on the page once the app runs.
def check_kept_contents(contents, page, results):
    try:
        check_page(contents, page, results)
    finally:
        leave_app(page, "Kept-contents")


# Checks the contents of the first page while another tab is selected and after that.
def check_page(contents, page, results):
    start_with_focus(page)
    fill_page(contents, page)
    check_used(contents, results, "Contents of a page that the user typed, selected and scrolled in")
    page.click_element(PLUS)
    hidden = contents.read(CONTENTS)
    results.check("Contents hidden with their page", not hidden.shown, f"the contents are {hidden}")
    page.click_element(FIRST_TAB)
    check_used(contents, results, "Contents of a page whose tab is selected again")
