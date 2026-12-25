# The checks of the toasts in a window that scrolls, in a real browser, for browser_subpath.py: the wheel over a toast,
# and the title and the X of a toast that the window has no room for. They run on a page with one tab, in windows too
# low for the strip and the content, which scroll as a whole.
from browser_app import (ALL_TOASTS, AT_END, AT_TOP, CLOSE_TOAST, DOWN, IN_WINDOW, LONG_ERROR, NEWEST_TOAST, PAGE_ERROR,
    SHOWN_PAGE, TOAST_STACK, meet_error, wait_for_start)
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_page import WHEEL_DISTANCE
from desktop.least_window import LEAST_SIZE
from driver.point import Point

# The width and the height of the page in CSS pixels: one with room for a short toast, that of the least window of the
# desktop app at a page scale of 200 percent, which has too little room for a long one, and that of the least window of
# Safari on macOS.
LOW = (LEAST_SIZE[0], 200)
LEAST = (LEAST_SIZE[0] // 2, LEAST_SIZE[1] // 2)
LEAST_SAFARI = (574, 130)

# The message of the short toast and that of the long one.
SHORT = "A short message"
LONG = "This message of the browser check is longer than the window has room for. " * 5

# How often the wheel turns at most, and the seconds to wait after each turn. A turn within half a second of the last
# one goes to the same element in Chromium, also when that one is at its end.
MOST_TURNS = 3
TURN_SECONDS = 5

# How far below the top of the stack the wheel turns, where a toast lies at the start and at the end of the stack.
INSET = 20

# Whether the stack has room for its toast.
FITS = f"{TOAST_STACK}.scrollHeight <= {TOAST_STACK}.clientHeight"

# Whether the window shows the end of the text of the toast.
TEXT_END_SHOWS = f"""(end => end > {TOAST_STACK}.getBoundingClientRect().top && end <= innerHeight)(
    document.querySelector('.toast-text').getBoundingClientRect().bottom)"""

# Whether the window shows the title and the X of the newest toast, and the number of toasts.
TITLE_IN_WINDOW = f"""['.toast-title', '.close-toast'].map(part => {NEWEST_TOAST}.querySelector(part))
    .map({IN_WINDOW})"""
TOAST_COUNT = f"{ALL_TOASTS}.length"


# Runs every check of this file on the page once the app runs. The page of the tab starts at its end, because in
# Chromium the first turn of the wheel over a toast scrolls that page while it can, and only a later turn the window.
# The picture makes the browser draw the page at its end before that turn.
def check_toast_scrolling(page, results):
    wait_for_start(page)
    page.set_size(*LOW)
    page.value(f"{SHOWN_PAGE}.scrollTop = {SHOWN_PAGE}.scrollHeight")
    page.value(meet_error(SHORT))
    page.wait_for(f"[{AT_TOP}, {FITS}]", [True, True])
    page.save_screenshot("Short-toast")
    turns = turns_to(page, AT_END)
    results.check("The wheel over a toast scrolls the window", turns == 1,
        f"the window is {page.value(DOWN)} down, after {turns} turns, expected 1")
    page.click_element(CLOSE_TOAST)
    page.wait_for(TOAST_COUNT, 0)
    check_long_toast(page, results)
    check_low_window(page, results)


# Checks in the least window that the wheel over a toast higher than it shows the end of the text first and then scrolls
# the window.
def check_long_toast(page, results):
    page.set_size(*LEAST)
    page.value(f"{DOWN} = 0")
    page.value(meet_error(LONG))
    page.wait_for(TOAST_COUNT, 1)
    page.wait_for(f"[{AT_TOP}, {FITS}, {TEXT_END_SHOWS}]", [True, False, False])
    page.save_screenshot("Long-toast-start")
    read = turns_to(page, TEXT_END_SHOWS)
    page.save_screenshot("Long-toast-end")
    scrolled = turns_to(page, AT_END)
    results.check("The wheel over a long toast shows its end and scrolls the window", read == 1 and scrolled,
        f"the end of the text showed after {read} turns, expected 1, and the end of the window after {scrolled} more")


# Checks in a window too low for a toast, with the window buttons that the page draws, that the title and the X of the
# newest toast show, for a toast that comes alone and for a longer one that comes after it.
def check_low_window(page, results):
    page.value(f"{CLOSE_TOAST}.click()")
    page.wait_for(TOAST_COUNT, 0)
    show_window(page, DRAWN_BUTTONS)
    page.set_size(*LEAST_SAFARI)
    page.value(meet_error(PAGE_ERROR))
    results.check_value(page, "A toast in a low window", TITLE_IN_WINDOW, [True, True])
    page.value(meet_error(LONG_ERROR))
    page.wait_for(TOAST_COUNT, 2)
    results.check_value(page, "The newest toast in a low window", TITLE_IN_WINDOW, [True, True])
    page.save_screenshot("Low-window-toast")


# After how many turns of the wheel over the toast the page shows the goal, or None when MOST_TURNS do not bring it.
def turns_to(page, goal):
    return next((turn for turn in range(1, MOST_TURNS + 1) if turn_shows(page, goal)), None)


# Turns the wheel down once over the toast, and gives whether the page then shows the goal.
def turn_shows(page, goal):
    stack = page.area_of(TOAST_STACK)
    page.turn_wheel(Point(stack.center.left, stack.top + INSET), WHEEL_DISTANCE)
    return page.waits_for(goal, True, TURN_SECONDS)
