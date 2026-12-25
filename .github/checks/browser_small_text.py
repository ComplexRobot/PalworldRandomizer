# The check of a text size below the standard one that the user sets in the browser, in a real browser, for
# browser_subpath.py. It runs on a page with one tab, gives the page a width in which the tabs fill the first row up to
# the room for the language button and the settings button, and reads whether the buttons lie over the last of them.
import math

from browser_app import wait_for_start
from browser_page import PAGE_WIDTH
from browser_strip_layout import LAST_TAB, STRIP, STRIP_END, add_tabs

# The text sizes that Chrome calls "Small" and one step less, in CSS pixels.
SMALL_SIZES = (12, 9)

# How many tabs fill the first row.
TABS_IN_ROW = 3

# The width of the page in which the last tab ends where the room for the buttons begins.
FILLED_WIDTH = f"""{LAST_TAB}.getBoundingClientRect().right
    + Number.parseFloat(getComputedStyle({STRIP}, '::before').width)"""

# Whether the last tab lies in the first row, and whether it ends before the area of the buttons.
CLEAR_OF_BUTTONS = f"""((tab, buttons) => [tab.top < buttons.bottom, tab.right <= buttons.left])(
    {LAST_TAB}.getBoundingClientRect(), {STRIP_END}.getBoundingClientRect())"""


# Checks at each small text size that the language button and the settings button cover no tab of the first row.
def check_small_text(page, results):
    wait_for_start(page)
    add_tabs(page, TABS_IN_ROW)

    for pixels in SMALL_SIZES:
        page.set_size(PAGE_WIDTH)
        page.set_text_size(pixels)
        page.set_size(math.ceil(page.value(FILLED_WIDTH)))
        results.check_value(page, f"Tabs clear of the language button at a text size of {pixels} pixels",
            CLEAR_OF_BUTTONS, [True, True])
        page.save_screenshot(f"Small-text-{pixels}")
