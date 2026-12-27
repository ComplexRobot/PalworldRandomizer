# The checks that a page keeps what the user did in it while another tab is selected, for browser_subpath.py: the typed
# text, the selected text, the scroll position of a box inside the page and the focus. The page is that of
# reporting_server, whose report script brings the box with a text box into it.
import json

from browser_app import PLUS, wait_for_start
from browser_page import SHIFT
from browser_pages import FIRST_TAB
from cases.contents_state import ContentsState
from cases.page_cases import CONTENTS, PAGE, SELECTED_WORD, TYPED_WORDS

# The text box of the contents, and how far the box around it is scrolled down.
TEXT_BOX = f"document.querySelector('[aria-label={json.dumps(CONTENTS)}]')"
DOWN = f"{TEXT_BOX}.parentElement.scrollTop"

# How far the wheel scrolls the box, in CSS pixels.
WHEEL_PIXELS = 300

# The state of the contents once the user typed, selected and scrolled.
USED = ContentsState(True, TYPED_WORDS, SELECTED_WORD, 0, WHEEL_PIXELS, CONTENTS)


# Checks under the name that the contents are in the state USED.
def check_used(contents, results, name):
    state = contents.read(CONTENTS)
    results.check(name, state == USED, f"the contents are {state}, expected {USED}")


# Puts contents into the page of the selected tab, the only one that shows, and brings them into the state USED.
def fill_page(contents, page):
    contents.put(PAGE, CONTENTS)
    page.click_element(TEXT_BOX)
    page.type_text(TYPED_WORDS)

    for _ in SELECTED_WORD:
        page.press_key("ArrowLeft", SHIFT)

    page.turn_wheel(page.area_of(TEXT_BOX).center, WHEEL_PIXELS)
    page.wait_for(DOWN, WHEEL_PIXELS)


# Runs every check of this file on the page once the app runs.
def check_kept_contents(contents, page, results):
    wait_for_start(page)
    page.emulate_focus()
    fill_page(contents, page)
    check_used(contents, results, "Contents of a page that the user typed, selected and scrolled in")
    page.click_element(PLUS)
    hidden = contents.read(CONTENTS)
    results.check("Contents hidden with their page", not hidden.shown, f"the contents are {hidden}")
    page.click_element(FIRST_TAB)
    check_used(contents, results, "Contents of a page whose tab is selected again")
