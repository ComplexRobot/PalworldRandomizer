# The checks of a window with more rows of tabs than it has room for, in a real browser, for browser_subpath.py. They
# run on a page with one tab, in the size of the least window of the desktop app, and add tabs: the page under the tabs
# keeps room to work, and the wheel, the keyboard and a finger scroll the window as a whole. In the scrolled window the
# language list, a drag of a tab, a toast and the window buttons work. A window whose tabs fit does not scroll. The
# parts of a desktop window come from browser_strip.py.
import time

from browser_app import meet_error, wait_for_start
from browser_languages import LANGUAGE_BUTTON, LIST_IN_WINDOW
from browser_pages import SHOWN_PAGE
from browser_strip import (BEFORE_THE_MIDDLE, CLICK_PLUS, LIST, NAME_ENTRIES, NAMES, SHOW_WINDOW, check_names,
    halfway_down, layout_of)
from cases.geometry import bottom, union
from driver.point import Point

# The width and the height of the least window in CSS pixels, and how many tabs fill it.
WIDTH = 480
HEIGHT = 360
MANY_TABS = 40

# The kinds of the window buttons: those of the system at the left, as on macOS, and those that the page draws.
WINDOW_KINDS = ("System", "Drawn")

# How far the checks scroll the window with a part of the second row under the window buttons, how far with the language
# button still in reach, and how far the wheel and the finger go, in CSS pixels.
SCROLLED = 60
SLIGHTLY_SCROLLED = 10
WHEEL_DISTANCE = 10000
FINGER_DISTANCE = 200

# The most presses of a key that scroll the page and then the window to their end, and the seconds to wait after each.
MOST_PRESSES = 12
KEY_SECONDS = 1

# In how many steps a finger moves, the seconds between two of them, and those that the finger then rests, so that the
# window scrolls no further once it lifts.
FINGER_MOVES = 10
MOVE_SECONDS = 0.03
REST_SECONDS = 0.3

# The message of the error that the checks make the page meet.
ERROR = "The browser check makes a page under many tabs meet this error."

# The element that scrolls as the window, how far it is down and can go, and whether it is at its top or at its end.
OWNER = "document.querySelector('.window')"
DOWN = f"{OWNER}.scrollTop"
SCROLL_ROOM = f"(owner => owner.scrollHeight - owner.clientHeight)({OWNER})"
AT_TOP = f"{DOWN} === 0"
AT_END = f"{DOWN} > 0 && Math.abs({SCROLL_ROOM} - {DOWN}) < 1"

# How far the window can scroll, its width without a scroll bar and the bottom edge of the status bar.
FRAME = f"""[{SCROLL_ROOM}, {OWNER}.clientWidth,
    document.querySelector('.status-bar').getBoundingClientRect().bottom]"""

# Whether the shown page has room for its search box and its first page button, each whole.
ROOM_IN_PAGE = f"""(page => ['.search-box', '.page-button'].map(part => page.querySelector(part))
    .map(part => [part, page].map(element => element.getBoundingClientRect()))
    .map(([part, area]) => part.top >= area.top && part.bottom <= area.bottom))({SHOWN_PAGE})"""

# Whether the window shows the whole content and ends with the status bar.
CONTENT_IN_WINDOW = f"""(([content, bar]) => [content.top >= 0, Math.abs(bar.bottom - {HEIGHT}) < 1])(
    ['.content', '.status-bar'].map(part => document.querySelector(part).getBoundingClientRect()))"""

# Whether the window shows each toast whole.
TOASTS_IN_WINDOW = """[...document.querySelectorAll('.toast')].map(toast => toast.getBoundingClientRect())
    .map(toast => toast.top >= 0 && toast.bottom <= innerHeight && toast.right <= innerWidth)"""


# Whether a press at the point hits an entry of the strip.
def hits_entry(point):
    return f"document.elementFromPoint({point.left}, {point.top})?.closest('.strip-entry') != null"


# Scrolls the window down by the pixels from its top.
def scroll_window(page, pixels):
    page.value(f"{DOWN} = {pixels}")


# Runs every check of this file on the page once the app runs.
def check_many_tabs(page, results):
    wait_for_start(page)
    page.emulate_focus()
    page.set_size(WIDTH, HEIGHT)
    check_one_tab(page, results)
    page.value(f"for (let count = 1; count < {MANY_TABS}; count++) {{ {CLICK_PLUS}; }}")
    page.wait_for(f"{LIST}.children.length", MANY_TABS + 1)
    results.check_value(page, "Room for the page under many tabs", ROOM_IN_PAGE, [True, True])
    check_wheel(page, results)
    check_keyboard(page, results)
    check_finger(page, results)
    check_language_list(page, results)
    check_drags(page, results)
    check_window_buttons(page, results)
    check_toast(page, results)


# Checks that the window with one tab fits, in a browser and with both kinds of window buttons, the wider of which
# leave the plus only the second row. The page keeps the parts of the last kind.
def check_one_tab(page, results):
    results.check_value(page, "One tab fits in a browser", FRAME, [0, WIDTH, HEIGHT])

    for kind in WINDOW_KINDS:
        page.value(f"{SHOW_WINDOW}('{kind}')")
        results.check_value(page, f"One tab fits beside window buttons of the kind {kind}", FRAME, [0, WIDTH, HEIGHT])


# Checks that the wheel over the tabs scrolls the window to its end, where it shows the whole content, and that the
# strip has no scroll bar of its own.
def check_wheel(page, results):
    page.send("Input.dispatchMouseEvent",
        {"type": "mouseWheel", "x": WIDTH / 2, "y": HEIGHT / 2, "deltaX": 0, "deltaY": WHEEL_DISTANCE})
    at_end = page.waits_for(AT_END, True)
    shown = page.value(CONTENT_IN_WINDOW)
    results.check("The wheel scrolls the window to the page", at_end and shown == [True, True],
        f"the window is at its end: {at_end}, and shows the whole content and the status bar at its bottom: {shown}")
    scrolling = layout_of(page).scrolling
    results.check("The strip of many tabs shows no scroll bar", scrolling == 0, f"{scrolling} parts can scroll")


# Checks that the keyboard scrolls the window from its end to its top and back, with the focus in the page.
def check_keyboard(page, results):
    for key, goal in (("PageUp", AT_TOP), ("PageDown", AT_END)):
        started = page.value(f"!({goal})")
        reached = any(scrolls_to(page, key, goal) for _ in range(MOST_PRESSES))
        results.check(f"The key {key} scrolls the window", started and reached,
            f"the window is {page.value(DOWN)} down of {page.value(SCROLL_ROOM)}")


# Presses the key that scrolls and gives whether the window then gets to the goal.
def scrolls_to(page, key, goal):
    page.press_key(key)
    return page.waits_for(goal, True, KEY_SECONDS)


# Checks that a finger that moves up from a tab scrolls the window.
def check_finger(page, results):
    scroll_window(page, 0)
    start = next(entry.center for entry in layout_of(page).entries
        if entry.top > FINGER_DISTANCE and bottom(entry) < HEIGHT)
    on_tab = page.value(hits_entry(start))
    move_finger(page, start, Point(start.left, start.top - FINGER_DISTANCE))
    scrolled = page.waits_for(f"{DOWN} > 0", True)
    results.check("A finger on a tab scrolls the window", on_tab and scrolled,
        f"the finger started on a tab: {on_tab}, and the window is {page.value(DOWN)} down")


# Puts a finger on the start, moves it to the end in FINGER_MOVES steps, rests it there and lifts it.
def move_finger(page, start, end):
    page.send("Emulation.setTouchEmulationEnabled", {"enabled": True})

    for step in range(FINGER_MOVES + 1):
        share = step / FINGER_MOVES
        point = {"x": start.left + (end.left - start.left) * share, "y": start.top + (end.top - start.top) * share}
        page.send("Input.dispatchTouchEvent",
            {"type": "touchMove" if step > 0 else "touchStart", "touchPoints": [point]})
        time.sleep(MOVE_SECONDS)

    time.sleep(REST_SECONDS)
    page.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.send("Emulation.setTouchEmulationEnabled", {"enabled": False})


# Checks that the language list opens below its button and in the window while this one is scrolled.
def check_language_list(page, results):
    scroll_window(page, SLIGHTLY_SCROLLED)
    page.click_element(LANGUAGE_BUTTON)
    fits = page.waits_for(LIST_IN_WINDOW, [True] * 4)
    down = page.value(DOWN)
    results.check("The language list in a scrolled window", fits and down == SLIGHTLY_SCROLLED,
        "below the button, in the window at the left, right and bottom: "
        f"{page.described(LIST_IN_WINDOW)}, with the window {down} down")
    page.press_key("Escape")


# Checks that the mouse and a finger that moves sideways each drag a tab onto the one before it in the scrolled window.
def check_drags(page, results):
    for name, drag in (("mouse", drag_by_mouse), ("finger", move_finger)):
        scroll_window(page, SCROLLED)
        page.value(NAME_ENTRIES)
        entries = layout_of(page).entries
        place = next(place for place, (first, second) in enumerate(zip(entries, entries[1:]))
            if first.top == second.top >= 0 and bottom(first) <= HEIGHT)
        start, end = entries[place + 1].center, halfway_down(entries[place], BEFORE_THE_MIDDLE)
        drag(page, start, end)
        moved = check_names(page, [*range(place), place + 1, place, *range(place + 2, MANY_TABS + 1)])
        down = page.value(DOWN)
        results.check(f"A drag by the {name} in a scrolled window", moved and down == SCROLLED,
            f"from {start} to {end}, the entries are then {page.value(NAMES)}, and the window is {down} down")


# Drags with the left button of the mouse from the start to the end.
def drag_by_mouse(page, start, end):
    page.press(start)
    page.drag(end)
    page.release(end)


# Checks for both kinds of window buttons that they and the move area keep their places and their looks while rows of
# tabs pass under them, and that a press there hits no tab.
def check_window_buttons(page, results):
    page.send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": WIDTH / 2, "y": HEIGHT / 2})

    for kind in WINDOW_KINDS:
        page.value(f"{SHOW_WINDOW}('{kind}')")
        scroll_window(page, 0)
        areas = layout_of(page).window_areas
        room = union(*areas)
        picture = picture_of(page, room)
        scroll_window(page, SCROLLED)
        down = page.value(DOWN)
        kept = layout_of(page).window_areas == areas
        is_same = picture_of(page, room) == picture
        hits = [page.value(hits_entry(area.center)) for area in areas]
        page.save_screenshot(f"Many-tabs-{kind}")
        results.check(f"Window buttons of the kind {kind} in a scrolled window",
            down == SCROLLED and kept and is_same and not any(hits),
            f"with the window {down} down, the buttons and the move area keep their places {areas}: {kept}, look the "
            f"same: {is_same}, and a press on each hits a tab: {hits}")


# The picture of the area of the page, as text.
def picture_of(page, area):
    clip = {"x": area.left, "y": area.top, "width": area.width, "height": area.height, "scale": 1}
    return page.send("Page.captureScreenshot", {"format": "png", "clip": clip})["data"]


# Checks that the window scrolled to its end shows a toast whole.
def check_toast(page, results):
    page.value(meet_error(ERROR))
    scroll_window(page, page.value(SCROLL_ROOM))
    results.check_value(page, "A toast in a scrolled window", TOASTS_IN_WINDOW, [True])
    page.save_screenshot("Many-tabs-toast")
