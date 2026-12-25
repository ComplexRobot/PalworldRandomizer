# The checks of the wheel over a toast in a window that scrolls, in a real browser, for browser_subpath.py. They run on
# a page with one tab, in windows too low for the strip and the content, which scroll as a whole.
from browser_app import meet_error, wait_for_start

# The width and the height of the page in CSS pixels: one with room for a short toast, and that of the least window of
# the desktop app at a page scale of 200 percent, which has too little room for a long one.
LOW = (480, 200)
LEAST = (240, 180)

# The message of the short toast and that of the long one.
SHORT = "A short message"
LONG = "This message of the browser check is longer than the window has room for. " * 5

# How far the wheel goes, how often it turns at most, and the seconds to wait after each turn. A turn within half a
# second of the last one goes to the same element in Chromium, also when that one is at its end.
WHEEL_DISTANCE = 1000
MOST_TURNS = 3
TURN_SECONDS = 1

# The element that scrolls as the window, and whether it is at its top or at its end.
OWNER = "document.querySelector('.window')"
AT_TOP = f"{OWNER}.scrollTop === 0"
AT_END = f"""((owner, down) => down > 0 && owner.scrollHeight - owner.clientHeight - down < 1)(
    {OWNER}, {OWNER}.scrollTop)"""

# How far below the top of the stack the wheel turns, where a toast lies at the start and at the end of the stack.
INSET = 20

# The stack of the toasts, and whether it has room for its toast.
STACK = "document.querySelector('.toast-stack')"
FITS = f"{STACK}.scrollHeight <= {STACK}.clientHeight"

# Whether the window shows the end of the text of the toast.
TEXT_END_SHOWS = f"""(end => end > {STACK}.getBoundingClientRect().top && end <= innerHeight)(
    document.querySelector('.toast-text').getBoundingClientRect().bottom)"""

# The button that closes the toast, and the number of toasts.
CLOSE = "document.querySelector('.close-toast')"
TOAST_COUNT = "document.querySelectorAll('.toast').length"


# Runs every check of this file on the page once the app runs.
def check_toast_scrolling(page, results):
    wait_for_start(page)
    page.set_size(*LOW)
    page.value(meet_error(SHORT))
    page.wait_for(f"[{AT_TOP}, {FITS}]", [True, True])
    results.check("The wheel over a toast scrolls the window", turns_to(page, AT_END),
        f"the window is {page.value(f'{OWNER}.scrollTop')} down")
    page.click_element(CLOSE)
    page.wait_for(TOAST_COUNT, 0)
    check_long_toast(page, results)


# Checks in the least window that the wheel over a toast higher than it shows the end of the text first and then scrolls
# the window.
def check_long_toast(page, results):
    page.set_size(*LEAST)
    page.value(f"{OWNER}.scrollTop = 0")
    page.value(meet_error(LONG))
    page.wait_for(TOAST_COUNT, 1)
    page.wait_for(f"[{AT_TOP}, {FITS}, {TEXT_END_SHOWS}]", [True, False, False])
    page.save_screenshot("Long-toast-start")
    read = turns_to(page, TEXT_END_SHOWS)
    page.save_screenshot("Long-toast-end")
    scrolled = turns_to(page, AT_END)
    results.check("The wheel over a long toast shows its end and scrolls the window", read and scrolled,
        f"the end of the text showed: {read}, and the window got to its end: {scrolled}")


# Turns the wheel over the toast until the page shows the goal, and gives whether it does.
def turns_to(page, goal):
    return any(turn_shows(page, goal) for _ in range(MOST_TURNS))


# Turns the wheel down once over the toast, and gives whether the page then shows the goal.
def turn_shows(page, goal):
    stack = page.area_of(STACK)
    page.send("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": stack.center.left, "y": stack.top + INSET,
        "deltaX": 0, "deltaY": WHEEL_DISTANCE})
    return page.waits_for(goal, True, TURN_SECONDS)
