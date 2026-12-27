# The checks of the docked tabs in a real browser, for browser_subpath.py, each case on a page with three tabs, of which
# the last is in use. The mouse alone, the keyboard alone and a finger alone each dock the first tab by its menu, bring
# its page into use and bring the tab back to the middle. They do so in a wide window, which marks the docked tab and
# the page in use, and in the least window of the desktop app with a text size of 200 percent, which shows the page in
# use alone. The checks look at both windows in a contrast theme too.
import json
from collections.abc import Callable
from dataclasses import dataclass

from browser_app import MENU, TOLERANCE, wait_for_start
from browser_contrast import LINE_CONTRAST, contrast_of
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_menu import tab_at
from browser_page import AREA_IN_REACH, RIGHT_BUTTON, SHIFT, WHEEL_DISTANCE, Page
from browser_phone import CONTROL_FAULTS, OPEN_LIST
from browser_strip_layout import add_tabs
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from cases.window_edge import DOCK_ROWS, UNDOCK, WindowEdge
from desktop.least_window import LEAST_SIZE
from driver.point import Point

# How many tabs each case has.
TABS = 3

# The rows of the menu that the checks pick, and how many rows the menu has.
DOCK_LEFT = DOCK_ROWS[WindowEdge.LEFT]
DOCK_BOTTOM = DOCK_ROWS[WindowEdge.BOTTOM]
ROWS = 14

# The width and the height of the desktop app's window at its first start, in CSS pixels.
FIRST_SIZE = (1000, 700)

# What a screen reader tells of a tab at the left edge.
LEFT_TEXT = "Docked at the left edge of the window"

# How many times at most the wheel turns, a finger moves or a key goes down until what the check looks for comes, and
# how far the wheel turns each time, in CSS pixels.
MOST_STEPS = 20
WHEEL_STEP = 100

# The element that had the focus before a key went down, which the page keeps meanwhile.
FOCUSED_BEFORE = "globalThis.browserCheckFocusedBefore"

# Ends once the open menu has scrolled no further for as many drawn frames.
STILL_FRAMES = 5
MENU_AT_REST = f"""new Promise(done => {{
    const look = (before, frames) => requestAnimationFrame(() => {{
        const down = {MENU}.scrollTop;
        const still = down === before ? frames + 1 : 0;
        still < {STILL_FRAMES} ? look(down, still) : done(true);
    }});
    look(null, 0);
}})"""

# How far inside a control its start and its end are looked for, in CSS pixels.
END_DEPTH = 4

# The part of the window with the tabs.
TAB_STRIP = ".tab-strip"

# Ends once Chromium has drawn what the page shows now. Until then a press on a new menu also reaches a scrollbar below
# it, faster than any user can press.
NEXT_DRAWN = "new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))))"

# The page of the tab, and its search box.
PAGE_OF = "(tab => document.querySelector(`[role=\"tabpanel\"][aria-labelledby=\"${tab.id}\"]`))"
BOX_OF = f"(tab => {PAGE_OF}(tab).querySelector('.search-box'))"

# The list of the borders between the pages, without those between the parts of a page.
PAGE_BORDERS = "[...document.querySelectorAll('.page-area > .docked-borders > .docked-border')]"

# For each tab the edge that its mark tells or null, the left, the top, the width and the height of its page in percent
# of the page area or null while the page does not show, whether the tab is the selected one, and whether the focus is
# in its page. A page that ends before a border counts up to the end of this border.
DOCKS = f"""(() => {{
    const area = document.querySelector('.page-area').getBoundingClientRect();
    const borders = {PAGE_BORDERS}.map(border => border.getBoundingClientRect());
    const endOf = (place, start, end) =>
        borders.find(border => Math.abs(border[start] - place[end]) < {TOLERANCE})?.[end] ?? place[end];
    return [...document.querySelectorAll('.tab')].map(tab => {{
        const page = {PAGE_OF}(tab);
        const place = page.parentElement.getBoundingClientRect();
        const {{ left, top }} = place;
        const percents = [(left - area.left) / area.width, (top - area.top) / area.height,
            (endOf(place, 'left', 'right') - left) / area.width, (endOf(place, 'top', 'bottom') - top) / area.height]
            .map(share => Math.round(100 * share));
        return [tab.querySelector('.docked-mark')?.dataset.edge ?? null, place.width > 0 ? percents : null,
            tab.ariaSelected === 'true', page.contains(document.activeElement)];
    }});
}})()"""

# The places of the pages in percent of the page area: the docked page at the left and the middle beside it, the docked
# page at the bottom and the middle above it, and the middle alone.
LEFT, BESIDE_LEFT = [0, 0, 33, 100], [33, 0, 67, 100]
BOTTOM, ABOVE_BOTTOM = [0, 67, 100, 33], [0, 0, 100, 67]
WHOLE = [0, 0, 100, 100]

# A tab whose page does not show.
HIDDEN = [None, None, False, False]

# The states of the tabs while the page in use shows alone: the first tab docked at the left with the page of the last
# tab in use and with its own, and the first tab back in the middle.
LAST_ALONE = [["Left", None, False, False], HIDDEN, [None, WHOLE, True, True]]
DOCKED_ALONE = [["Left", WHOLE, True, True], HIDDEN, HIDDEN]
FIRST_IN_MIDDLE = [[None, WHOLE, True, True], HIDDEN, HIDDEN]

# The text of the row with the focus once the menu shows the row whole, else null.
FOCUSED_ROW = f"""(() => {{
    const row = document.activeElement;
    const menu = {MENU};

    if (menu === null || !menu.contains(row) || row === menu) {{
        return null;
    }}

    const [box, area] = [row, menu].map(part => part.getBoundingClientRect());
    return box.top >= Math.max(area.top, 0) - {TOLERANCE}
        && box.bottom <= Math.min(area.bottom, innerHeight) + {TOLERANCE}
        && row.matches(':focus-visible') ? row.textContent : null;
}})()"""

# The names of the controls of the page in use whose start or end a scroll does not bring into reach. A page button is
# higher than the least window when the text is large, so its ends come into reach one after the other. In the end each
# part that scrolls is back at its place.
ENDS_OUT_OF_REACH = f"""(() => {{
    const page = {PAGE_OF}(document.querySelector('.tab[aria-selected=true]'));
    const places = [document.querySelector('.window'), page].map(part => [part, part.scrollTop]);
    const missed = [...page.querySelectorAll('button, input')].flatMap(control => ['start', 'end'].filter(block => {{
        control.scrollIntoView({{ block }});
        const {{ left, right, top, bottom }} = control.getBoundingClientRect();
        const y = block === 'start' ? top + {END_DEPTH} : bottom - {END_DEPTH};
        return !control.contains(document.elementFromPoint((left + right) / 2, y));
    }}).map(block => `${{control.ariaLabel ?? control.textContent}}, ${{block}}`));
    places.forEach(([part, top]) => {{
        part.scrollTop = top;
    }});
    return missed;
}})()"""

# The colors of the line at the top of the page of the first tab and of that of the last one, of the mark of the first
# tab, and of the backgrounds of the window and of that tab, each as red, green and blue.
LOOKS = f"""(() => {{
    const colorOf = (part, name) => getComputedStyle(part)[name].match(/[0-9.]+/g).slice(0, 3).map(Number);
    const [first, last] = [{tab_at(0)}, {tab_at(TABS - 1)}];
    return [...[first, last].map(tab => colorOf({PAGE_OF}(tab).parentElement, 'borderTopColor')),
        colorOf(first.querySelector('.docked-mark'), 'borderLeftColor'),
        colorOf(document.querySelector('.window'), 'backgroundColor'), colorOf(first, 'backgroundColor')];
}})()"""


# The row of the open menu with the name, or undefined.
def row_of(name):
    return f"[...{MENU}?.querySelectorAll('button') ?? []].find(row => row.textContent === {json.dumps(name)})"


# Whether the element that the expression gives has the focus.
def is_focused(element):
    return f"document.activeElement === {element}"


# Scrolls the element into the window, as a user first does with what is out of sight, and returns its expression.
def shown(page, element):
    page.value(f"{element}.scrollIntoView({{ block: 'nearest' }})")
    return element


# Brings the last tab into use by a click.
def use_last_tab(page):
    page.click_element(shown(page, tab_at(TABS - 1)))
    page.wait_for(f"{tab_at(TABS - 1)}.ariaSelected", "true")


# Opens the menu of the tab at the place, by default the first one, by the mouse.
def open_by_mouse(page, place=0):
    page.click_element(shown(page, tab_at(place)), RIGHT_BUTTON)
    page.wait_for(f"{MENU} !== null && {MENU}.contains(document.activeElement)", True)
    page.value(NEXT_DRAWN)


# Opens the menu of the first tab by the event that Chromium sends the page when a finger rests on the tab. The check
# sends the event itself, because the emulated finger of Chromium never counts as one that rests.
def open_by_finger(page):
    page.value(f"""(tab => {{
        const {{ left, top, width, height }} = tab.getBoundingClientRect();
        tab.dispatchEvent(new PointerEvent('contextmenu', {{ bubbles: true, cancelable: true, pointerType: 'touch',
            clientX: left + width / 2, clientY: top + height / 2 }}));
    }})({shown(page, tab_at(0))})""")
    page.wait_for(f"{MENU} !== null && {MENU}.contains(document.activeElement)", True)


# Repeats the step until the expression gives True, for MOST_STEPS steps at most. Each step waits for its own effect, so
# that no slow page gets one step too many. What follows fails when the expression never gives True.
def repeat_until(page, expression, step):
    for _ in range(MOST_STEPS):
        if page.value(expression):
            return

        step()


# Presses the key, and waits until the focus is on another element.
def press_to_next(page, key, modifiers=0):
    page.value(f"void ({FOCUSED_BEFORE} = document.activeElement)")
    page.press_key(key, modifiers)
    page.wait_for(f"document.activeElement !== {FOCUSED_BEFORE}", True)


# Scrolls the open menu in the way of the step until the row of the name is in reach. Each time the menu has to move and
# then come to rest.
def scroll_to_row(page, name, step):
    # Takes the step, and waits for its end.
    def scroll():
        before = page.value(f"{MENU}.scrollTop")
        step()
        page.wait_for(f"{MENU}.scrollTop !== {before}", True)
        page.value(MENU_AT_REST)

    repeat_until(page, f"{AREA_IN_REACH}({row_of(name)}) !== null", scroll)


# Turns the wheel over the open menu until the row of the name is in reach, and clicks the row.
def click_row(page, name):
    scroll_to_row(page, name, lambda: page.turn_wheel(page.area_of(MENU).center, WHEEL_STEP))
    page.click_element(row_of(name))


# Scrolls the open menu by a finger until the row of the name is in reach, and taps the row.
def tap_row(page, name):
    scroll_to_row(page, name, lambda: move_menu_up(page))
    page.tap_element(row_of(name))


# Moves a finger up over a third of the height of the open menu.
def move_menu_up(page):
    area = page.area_of(MENU)
    page.drag_by_finger(area.center, Point(area.center.left, area.center.top - area.height / 3))


# What the mouse and a finger each do in their own way: open the menu of the first tab, pick the row of a name in it and
# press an element.
@dataclass(frozen=True)
class Hand:
    open_menu: Callable[[Page], None]
    pick_row: Callable[[Page, str], None]
    press: Callable[[Page, str], None]


MOUSE = Hand(open_by_mouse, click_row, Page.click_element)
FINGER = Hand(open_by_finger, tap_row, Page.tap_element)


# Presses the keys that open the menu of the tab with the focus, moves down to the row of the name and presses Enter.
def press_row(page, name):
    page.press_key("F10", SHIFT)
    page.wait_for(FOCUSED_ROW, "New tab")
    repeat_until(page, f"document.activeElement.textContent === {json.dumps(name)}",
        lambda: press_to_next(page, "ArrowDown"))
    page.wait_for(FOCUSED_ROW, name)
    page.press_key("Enter")


# Docks the first tab by the mouse at the left and then at the bottom edge, brings its page into use by a click, uses
# the page in the middle again and brings the first tab back.
def check_mouse(page, results, state):
    open_by_mouse(page)
    click_row(page, DOCK_LEFT)
    results.check_value(page, f"Tab docked at the left by the mouse {state}", DOCKS,
        [["Left", LEFT, False, False], HIDDEN, [None, BESIDE_LEFT, True, True]])
    open_by_mouse(page)
    click_row(page, DOCK_BOTTOM)
    results.check_value(page, f"Docked tab moved to the bottom by the mouse {state}", DOCKS,
        [["Bottom", BOTTOM, False, False], HIDDEN, [None, ABOVE_BOTTOM, True, True]])
    page.click_element(shown(page, f"{BOX_OF}({tab_at(0)})"))
    results.check_value(page, f"Docked page in use after a click {state}", DOCKS,
        [["Bottom", BOTTOM, True, True], HIDDEN, [None, ABOVE_BOTTOM, False, False]])
    results.check_value(page, f"Focus in the clicked box {state}", is_focused(f"{BOX_OF}({tab_at(0)})"), True)
    use_last_tab(page)
    open_by_mouse(page)
    click_row(page, UNDOCK)
    results.check_value(page, f"Tab brought back by the mouse {state}", DOCKS, FIRST_IN_MIDDLE)


# Moves the focus from the search box to the first tab, docks it, goes on into its page and brings the tab back, all by
# the keyboard. In a small window, which shows the page in use alone, Enter first selects the docked tab.
def check_keyboard(page, results, state, is_small=False):
    page.value(f"{BOX_OF}({tab_at(TABS - 1)}).focus()")
    repeat_until(page, "document.activeElement.matches('.tab')", lambda: press_to_next(page, "Tab", SHIFT))
    page.press_key("ArrowRight")
    results.check_value(page, f"Focus on the first tab by the keyboard {state}", is_focused(tab_at(0)), True)
    press_row(page, DOCK_LEFT)
    docked, middle = (None, WHOLE) if is_small else (LEFT, BESIDE_LEFT)
    results.check_value(page, f"Tab docked by the keyboard {state}", DOCKS,
        [["Left", docked, False, False], HIDDEN, [None, middle, True, False]])
    results.check_value(page, f"Focus back on the docked tab {state}", is_focused(tab_at(0)), True)

    if is_small:
        page.press_key("Enter")
        page.area_of(f"{PAGE_OF}({tab_at(0)})")
        docked, middle = WHOLE, None

    repeat_until(page, is_focused(f"{BOX_OF}({tab_at(0)})"), lambda: press_to_next(page, "Tab"))
    results.check_value(page, f"Docked page in use after the Tab key {state}", DOCKS,
        [["Left", docked, True, True], HIDDEN, [None, middle, False, False]])
    repeat_until(page, "document.activeElement.matches('.tab')", lambda: press_to_next(page, "Tab", SHIFT))
    press_row(page, UNDOCK)
    results.check_value(page, f"Tab brought back by the keyboard {state}", DOCKS,
        [[None, WHOLE, True, False], HIDDEN, HIDDEN])


# Checks that the keyboard, the mouse and the window itself show each row of the menu of the first tab whole. The page
# in use, that of the last tab, has the focus in the end.
def check_rows(page, results, state):
    page.value(f"{tab_at(0)}.focus({{ focusVisible: true }})")
    page.press_key("F10", SHIFT)
    page.wait_for(FOCUSED_ROW, "New tab")
    names = page.value(f"[...{MENU}.querySelectorAll('button')].map(row => row.textContent)")
    seen = []

    for name in names:
        seen.append(page.waits_for(FOCUSED_ROW, name))
        page.press_key("ArrowDown")

    results.check(f"Each row in reach of the keyboard {state}", len(names) == ROWS and all(seen),
        f"the rows {names} showed whole with the focus: {seen}")
    page.save_screenshot(f"Tab-menu-{state.replace(' ', '-')}")
    results.check_value(page, f"Rows whole {state}", f"[{CONTROL_FAULTS}({json.dumps(OPEN_LIST)}), {CUT_TEXTS}]",
        [[], []])
    page.turn_wheel(page.area_of(MENU).center, -WHEEL_DISTANCE)
    results.check_value(page, f"First row after the wheel {state}", f"{AREA_IN_REACH}({row_of(names[0])}) !== null",
        True)
    page.turn_wheel(page.area_of(MENU).center, WHEEL_DISTANCE)
    results.check_value(page, f"Last row after the wheel {state}", f"{AREA_IN_REACH}({row_of(names[-1])}) !== null",
        True)
    page.press_key("Escape")
    page.wait_for(f"{MENU} === null", True)
    page.value(f"{BOX_OF}({tab_at(TABS - 1)}).focus()")


# Docks the first tab by the hand in a small window, which goes on to show the page in use alone, brings the docked page
# into use by its tab and brings the tab back. Each control and text can be reached and read meanwhile.
def check_alone(page, results, hand, state):
    hand.open_menu(page)
    hand.pick_row(page, DOCK_LEFT)
    results.check_value(page, f"Page in use alone after another one docked {state}", DOCKS, LAST_ALONE)
    hand.press(page, shown(page, tab_at(0)))
    results.check_value(page, f"Docked page alone after a press on its tab {state}", DOCKS, DOCKED_ALONE)
    page.save_screenshot(f"Docked-page-alone-{state.replace(' ', '-')}")
    results.check_value(page, f"Controls beside a docked page {state}",
        f"[{CONTROL_FAULTS}('{TAB_STRIP}'), {ENDS_OUT_OF_REACH}]", [[], []])
    results.check_value(page, f"Texts beside a docked page {state}", CUT_TEXTS, [])
    hand.open_menu(page)
    hand.pick_row(page, UNDOCK)
    results.check_value(page, f"Tab brought back {state}", DOCKS, FIRST_IN_MIDDLE)


# Checks that the line of the page in use, the last one, stands out from that of the other page and from the background,
# and the mark of the docked tab from its tab.
def check_looks(page, results, state):
    page.save_screenshot(f"Docked-tab-{state.replace(' ', '-')}")
    other_line, used_line, mark, window, tab = page.value(LOOKS)
    stands_out = min(contrast_of(used_line, color) for color in (other_line, window)) >= LINE_CONTRAST
    results.check(f"Line of the page in use {state}", stands_out,
        f"the line is {used_line}, that of the other page {other_line} and the background {window}")
    results.check(f"Mark of the docked tab {state}", contrast_of(mark, tab) >= LINE_CONTRAST,
        f"the mark is {mark}, and the background {tab}")


# Checks what a screen reader tells of the docked tab, and the marks with the colors of the app and in a contrast theme.
def check_marks(page, results):
    open_by_mouse(page)
    click_row(page, DOCK_LEFT)
    use_last_tab(page)
    nodes = page.send("Accessibility.getFullAXTree")["nodes"]
    told = sorted(node.get("description", {}).get("value", "") for node in nodes
        if node.get("role", {}).get("value") == "tab")
    results.check("A screen reader tells the edge of the docked tab alone", told == ["", "", LEFT_TEXT],
        f"it tells of the tabs {told}")
    check_looks(page, results, "in the colors of the app")
    page.emulate_contrast_theme(True)
    check_looks(page, results, "in a contrast theme")
    check_rows(page, results, "in a contrast theme")
    page.emulate_contrast_theme(False)
    open_by_mouse(page)
    click_row(page, UNDOCK)
    use_last_tab(page)


# Starts the app and gives it the tabs. The last one is in use.
def prepare(page):
    wait_for_start(page)
    page.emulate_focus()
    add_tabs(page, TABS)
    page.wait_for(is_focused(f"{BOX_OF}({tab_at(TABS - 1)})"), True)


# Runs the checks of the least window of the desktop app with the large text on the page. In the end the window grows,
# and the docked tab is back at its place beside the middle.
def check_least_window(page, results):
    show_window(page, DRAWN_BUTTONS)
    page.set_text_size(LARGE)
    page.set_size(*LEAST_SIZE)
    state = "in the least window with large text"
    check_rows(page, results, state)
    check_alone(page, results, MOUSE, state)
    use_last_tab(page)
    check_keyboard(page, results, state, True)
    use_last_tab(page)
    page.emulate_contrast_theme(True)
    check_alone(page, results, MOUSE, f"{state} and a contrast theme")
    page.emulate_contrast_theme(False)
    open_by_mouse(page)
    click_row(page, DOCK_LEFT)
    page.wait_for(DOCKS, DOCKED_ALONE)
    page.set_text_size(STANDARD)
    page.set_size()
    results.check_value(page, "Pages at their places again in a window that grew", DOCKS,
        [["Left", LEFT, True, True], HIDDEN, [None, BESIDE_LEFT, False, False]])


# Runs the checks of the mouse and of the keyboard on the page once the app runs.
def check_docked_tabs(page, results):
    prepare(page)
    state = "in a wide window"
    check_mouse(page, results, state)
    use_last_tab(page)
    check_keyboard(page, results, state)
    use_last_tab(page)
    check_marks(page, results)
    check_least_window(page, results)


# Docks the first tab by a finger, which scrolls its menu and taps a row, brings its page into use by a tap and brings
# the tab back.
def check_finger(page, results, state):
    open_by_finger(page)
    tap_row(page, DOCK_LEFT)
    results.check_value(page, f"Tab docked by a finger {state}", DOCKS,
        [["Left", LEFT, False, False], HIDDEN, [None, BESIDE_LEFT, True, True]])
    page.tap_element(shown(page, f"{BOX_OF}({tab_at(0)})"))
    results.check_value(page, f"Docked page in use after a tap {state}", DOCKS,
        [["Left", LEFT, True, True], HIDDEN, [None, BESIDE_LEFT, False, False]])
    page.tap_element(shown(page, tab_at(TABS - 1)))
    open_by_finger(page)
    tap_row(page, UNDOCK)
    results.check_value(page, f"Tab brought back by a finger {state}", DOCKS, FIRST_IN_MIDDLE)


# Runs the checks of a finger on the page once the app runs, in the first window of the desktop app and in the least one
# with the large text.
def check_docked_tabs_by_finger(page, results):
    prepare(page)
    page.set_size(*FIRST_SIZE)
    check_finger(page, results, "in the first window of the desktop app")
    page.tap_element(shown(page, tab_at(TABS - 1)))
    page.set_text_size(LARGE)
    page.set_size(*LEAST_SIZE)
    check_alone(page, results, FINGER, "by a finger in the least window with large text")
