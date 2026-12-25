# The checks of a window with more rows of tabs than it has room for, in a real browser, for browser_subpath.py. They
# run on a page with one tab, in the size of the least window of the desktop app, and add tabs: the page under the tabs
# keeps room to work, and the wheel, the keyboard and a finger scroll the window as a whole. In the scrolled window the
# language list, a drag of a tab and the window buttons work, a toast shows whole, and the page of a tab comes into view
# unless a press on an entry of the strip selects the tab. A window too low for a toast shows the title and the button
# that closes it. A window whose tabs fit does not scroll, shows a toast at the top of the content, and lets a finger
# drag a tab up to another row. The parts of a desktop window come from browser_strip.py.
import time
from functools import partial

from browser_app import meet_error, wait_for_start
from browser_languages import LANGUAGE_BUTTON, LIST_IN_WINDOW
from browser_page import CONTROL, SHIFT
from browser_pages import SHOWN_PAGE
from browser_strip import (BEFORE_THE_MIDDLE, CLICK_PLUS, KINDS, LIST, NAME_ENTRIES, NAMES, SELECTED, SHOW_WINDOW,
    check_names, close_button, halfway_down, layout_of)
from browser_text_size import MESSAGE, NEWEST_TOAST
from cases.geometry import bottom, right, union
from driver.point import Point

# The width and the height of the least window in CSS pixels, how many tabs fit in it in more than one row, and how many
# are more than it has room for.
WIDTH = 480
HEIGHT = 360
FITTING_TABS = 4
MANY_TABS = 40

# The width and the height of the page in the least window of Safari on macOS.
LEAST_PAGE = (574, 130)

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

# Whether the window shows the element whole and below the window buttons, with nothing over its middle, for each toast
# and for the title and the close button of the newest one.
IN_WINDOW = f"""element => {{
    const {{ left, top, right, bottom }} = element.getBoundingClientRect();
    const buttons = document.querySelector('.window-buttons')?.getBoundingClientRect().bottom ?? 0;
    return left >= 0 && top >= buttons && bottom <= innerHeight && right <= {OWNER}.clientWidth
        && element.contains(document.elementFromPoint((left + right) / 2, (top + bottom) / 2));
}}"""
TOASTS_IN_WINDOW = f"[...document.querySelectorAll('.toast')].map({IN_WINDOW})"
TITLE_IN_WINDOW = f"""['.toast-title', '.close-toast'].map(part => {NEWEST_TOAST}.querySelector(part))
    .map({IN_WINDOW})"""

# How far the stack of toasts lies below the top of the content and before its right end, and the button that closes a
# toast.
TOASTS_IN_CONTENT = """(([stack, content]) => [stack.top - content.top, content.right - stack.right])(
    ['.toast-stack', '.content'].map(part => document.querySelector(part).getBoundingClientRect()))"""
CLOSE_TOAST = "document.querySelector('.close-toast')"

# The keys that select, close and bring back a tab, each with what it does, its modifier flags and the place of the tab
# that is selected then, pressed one after the other.
SHORTCUTS = (("select the first tab", "Digit1", CONTROL, 0), ("select it again", "Digit1", CONTROL, 0),
    ("select the next tab", "Tab", CONTROL, 1), ("close it", "KeyW", CONTROL, 2),
    ("bring it back", "KeyT", CONTROL | SHIFT, 1))

# The settings button, and the button of the plus.
SETTINGS_BUTTON = "document.querySelector('.strip-end').lastElementChild"
PLUS_BUTTON = f"{LIST}.lastElementChild.querySelector('button')"


# Whether a press at the point hits an entry of the strip.
def hits_entry(point):
    return f"document.elementFromPoint({point.left}, {point.top})?.closest('.strip-entry') != null"


# Scrolls the window down by the pixels from its top.
def scroll_window(page, pixels):
    page.value(f"{DOWN} = {pixels}")


# Adds tabs to the page with one tab or more until it has the count.
def add_tabs(page, count):
    missing = count + 1 - page.value(f"{LIST}.children.length")
    page.value(f"for (let count = 0; count < {missing}; count++) {{ {CLICK_PLUS}; }}")
    page.wait_for(f"{LIST}.children.length", count + 1)


# Runs every check of this file on the page once the app runs.
def check_many_tabs(page, results):
    wait_for_start(page)
    page.emulate_focus()
    page.set_size(WIDTH, HEIGHT)
    check_one_tab(page, results)
    check_finger_across_rows(page, results)
    add_tabs(page, MANY_TABS)
    results.check_value(page, "Room for the page under many tabs", ROOM_IN_PAGE, [True, True])
    check_wheel(page, results)
    check_keyboard(page, results)
    check_finger(page, results)
    check_language_list(page, results)
    check_drags(page, results)
    check_window_buttons(page, results)
    check_presses(page, results)
    check_shown_page(page, results)
    check_toast(page, results)
    check_low_window(page, results)


# Checks that the window with one tab fits, in a browser and with both kinds of window buttons, the wider of which
# leave the plus only the second row, and that a toast lies at the top right of the content there. The page keeps the
# parts of the last kind.
def check_one_tab(page, results):
    results.check_value(page, "One tab fits in a browser", FRAME, [0, WIDTH, HEIGHT])
    page.value(meet_error(ERROR))
    page.wait_for(TOASTS_IN_WINDOW, [True])
    results.check_value(page, "A toast in a window whose tabs fit", TOASTS_IN_CONTENT, [0, 0])
    page.click_element(CLOSE_TOAST)
    page.wait_for(TOASTS_IN_WINDOW, [])

    for kind in WINDOW_KINDS:
        page.value(f"{SHOW_WINDOW}('{kind}')")
        results.check_value(page, f"One tab fits beside window buttons of the kind {kind}", FRAME, [0, WIDTH, HEIGHT])


# Checks that a finger that moves straight up drags a tab of the second row before the first one while the window cannot
# scroll.
def check_finger_across_rows(page, results):
    add_tabs(page, FITTING_TABS)
    page.value(NAME_ENTRIES)
    entries = layout_of(page).entries
    end = halfway_down(entries[0], BEFORE_THE_MIDDLE)
    place = next(place for place, entry in enumerate(entries)
        if entry.top == bottom(entries[0]) and entry.left <= end.left < right(entry))
    room = page.value(SCROLL_ROOM)
    move_finger(page, Point(end.left, entries[place].center.top), end)
    others = [other for other in range(FITTING_TABS + 1) if other != place]
    moved = check_names(page, [place, *others])
    results.check("A finger drags a tab up while the window cannot scroll", moved and room == 0,
        f"the window can scroll by {room}, and the entries are {page.value(NAMES)} after a drag of entry {place}")


# Checks that the wheel over the tabs scrolls the window to its end, where it shows the whole content, and that the
# strip has no scroll bar of its own.
def check_wheel(page, results):
    scroll_window(page, 0)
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


# Checks that a press of the mouse on a tab, on its X and on its Undo item, and a tap of a finger on another tab, leave
# the window where it is.
def check_presses(page, results):
    scroll_window(page, SCROLLED)
    entries = layout_of(page).entries
    place = next(place for place, entry in enumerate(entries) if entry.top > HEIGHT / 2)
    page.click(entries[place].center)
    downs = [down_once(page, SELECTED, place)]
    page.click_element(close_button(place))
    downs.append(down_once(page, SELECTED, place + 1))
    page.click_element(f"{LIST}.children[{place}].querySelector('.undo')")
    downs.append(down_once(page, SELECTED, place))
    tap(page, entries[place - 1].center)
    downs.append(down_once(page, SELECTED, place - 1))
    results.check("A press on a tab, its X or its Undo item leaves the window in place", downs == [SCROLLED] * 4,
        f"the window was {SCROLLED} down, and after each of the presses {downs}, None where it did not act")


# How far the window is down once the expression gives the value, or None when it does not.
def down_once(page, expression, value):
    return page.value(DOWN) if page.waits_for(expression, value, KEY_SECONDS) else None


# Taps the point with a finger.
def tap(page, point):
    page.send("Emulation.setTouchEmulationEnabled", {"enabled": True})
    page.send("Input.dispatchTouchEvent",
        {"type": "touchStart", "touchPoints": [{"x": point.left, "y": point.top}]})
    page.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.send("Emulation.setTouchEmulationEnabled", {"enabled": False})


# Checks that the window scrolls from its top to the page of the tab that a key, the plus or the settings button opens,
# selects or brings back, also when the tab was the selected one.
def check_shown_page(page, results):
    count = page.value(KINDS).count("tab")
    missed = [name for name, key, modifiers, selected in (*SHORTCUTS, ("open a tab", "KeyT", CONTROL, count))
        if not shows_page(page, partial(page.press_key, key, modifiers), selected)]
    results.check("A shortcut shows the page of its tab", not missed, f"the window does not show it after {missed}")
    check_keys_on_tabs(page, results)
    page.press_key("KeyT", CONTROL | SHIFT)
    page.wait_for(f"{KINDS}.includes('undo')", False)
    plus_in_window = f"{DOWN} + {PLUS_BUTTON}.getBoundingClientRect().bottom - {HEIGHT}"
    by_plus = shows_page(page, partial(page.click_element, PLUS_BUTTON), count + 1, plus_in_window)
    by_settings = shows_page(page, partial(page.click_element, SETTINGS_BUTTON), count + 2)
    results.check("A click on the plus or on the settings button shows the new page", by_plus and by_settings,
        f"the plus shows it: {by_plus}, and the settings button: {by_settings}")


# Checks that Enter on a tab and Delete on the selected one show the page of the tab that is selected then, and that
# Delete on another tab does not scroll the window to the page.
def check_keys_on_tabs(page, results):
    entered = shows_page(page, partial(press_on_tab, page, 0, "Enter"), 0)
    deleted = shows_page(page, partial(press_on_tab, page, 0, "Delete"), 1)
    page.press_key("KeyT", CONTROL | SHIFT)
    page.wait_for(SELECTED, 0)
    scroll_window(page, 0)
    press_on_tab(page, 1, "Delete")
    page.wait_for(f"{KINDS}[1]", "undo")
    down = page.value(DOWN)
    results.check("Enter and Delete on the selected tab show a page", entered and deleted and down == 0,
        f"Enter shows it: {entered}, Delete on the selected tab: {deleted}, and the window is {down} down after "
        "Delete on another tab")


# Gives the tab at the place among the entries the keyboard focus and presses the key.
def press_on_tab(page, place, key):
    page.value(f"{LIST}.children[{place}].querySelector('.tab').focus({{ focusVisible: true }})")
    page.press_key(key)


# Whether the action, with the window as far down as told, selects the tab at the place among the entries, and the
# window then shows its page whole.
def shows_page(page, act, selected, start="0"):
    page.value(f"{DOWN} = {start}")
    act()
    shown = f"[{SELECTED}, {AT_END}, ...{CONTENT_IN_WINDOW}]"
    return page.waits_for(shown, [selected, True, True, True], KEY_SECONDS)


# Checks that a toast that comes while the window is at its top shows whole and leaves the window there, and that it
# also shows whole at the end.
def check_toast(page, results):
    scroll_window(page, 0)
    page.value(meet_error(ERROR))
    shown = f"[{DOWN}, ...{TOASTS_IN_WINDOW}]"
    results.check_value(page, "A toast that comes at the top of the window", shown, [0, True])
    page.save_screenshot("Many-tabs-toast-top")
    scroll_window(page, page.value(SCROLL_ROOM))
    results.check_value(page, "A toast in a scrolled window", TOASTS_IN_WINDOW, [True])
    page.save_screenshot("Many-tabs-toast")


# Checks in a window too low for a toast that the title and the close button of the newest one show, once for the toast
# of the check before and once more for a longer one that comes.
def check_low_window(page, results):
    page.set_size(*LEAST_PAGE)
    results.check_value(page, "A toast in a low window", TITLE_IN_WINDOW, [True, True])
    page.value(meet_error(MESSAGE))
    page.wait_for("document.querySelectorAll('.toast').length", 2)
    results.check_value(page, "The newest toast in a low window", TITLE_IN_WINDOW, [True, True])
    page.save_screenshot("Low-window-toast")
