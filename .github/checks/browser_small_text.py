# The check of a text size below the standard one that the user sets in the browser, in a real browser, for
# browser_subpath.py. It runs on a page with one tab, gives the page a width in which the tabs fill the first row up to
# the room for the language button and the settings button, and reads whether the buttons lie over the last of them.
import math

from browser_app import PLUS, wait_for_start
from browser_page import PAGE_WIDTH

# The text sizes that Chrome calls "Small" and one step less, in CSS pixels.
SMALL_SIZES = (12, 9)

# How many tabs the check adds to the first one, and how many tabs fill the first row then.
ADDED_TABS = 2
TABS_IN_ROW = ADDED_TABS + 1

# The font size of the root element, which is the text size of the browser.
ROOT_SIZE = "getComputedStyle(document.documentElement).fontSize"

# The last tab, and the width of the page in which it ends where the room for the buttons begins.
LAST_TAB = "[...document.querySelectorAll('.tab')].at(-1).getBoundingClientRect()"
FILLED_WIDTH = f"""{LAST_TAB}.right
    + Number.parseFloat(getComputedStyle(document.querySelector('.tab-strip'), '::before').width)"""

# Whether the last tab lies in the first row, and whether it ends before the area of the buttons.
CLEAR_OF_BUTTONS = f"""((tab, buttons) => [tab.top < buttons.bottom, tab.right <= buttons.left])(
    {LAST_TAB}, document.querySelector('.strip-end').getBoundingClientRect())"""


# Checks at each small text size that the language button and the settings button cover no tab of the first row.
def check_small_text(page, results):
    wait_for_start(page)

    for _ in range(ADDED_TABS):
        page.value(f"{PLUS}.click()")

    page.wait_for("document.querySelectorAll('.tab').length", TABS_IN_ROW)

    for pixels in SMALL_SIZES:
        page.set_size(PAGE_WIDTH)
        page.send("Page.setFontSizes", {"fontSizes": {"standard": pixels}})
        page.wait_for(ROOT_SIZE, f"{pixels}px")
        page.set_size(math.ceil(page.value(FILLED_WIDTH)))
        results.check_value(page, f"Tabs clear of the language button at a text size of {pixels} pixels",
            CLEAR_OF_BUTTONS, [True, True])
        page.save_screenshot(f"Small-text-{pixels}")
