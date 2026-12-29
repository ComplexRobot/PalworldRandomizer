# The checks of the docked tabs in a real browser, for browser_subpath.py, each case on a page with three tabs, of which
# the last is in use. The mouse alone, the keyboard alone and a finger alone each dock the first tab by its menu, bring
# its page into use and bring the tab back to the middle. They do so in a wide window, which marks the docked tab and
# the page in use, and in the least window of the desktop app with a text size of 200 percent, which shows the page in
# use alone. The checks look at both windows in a contrast theme too.
import json
from collections.abc import Callable
from dataclasses import dataclass

from browser_app import APP_WINDOW, MENU, NOT_IN_HIDDEN, NOTE_SCROLL_PLACES, TOLERANCE, close_menu, is_focused
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_docked_parts import (BOX_OF, DOCK_BOTTOM, DOCK_LEFT, DOCKS, MENU_HAS_FOCUS, PAGE_OF, TABS, WHOLE,
    check_looks, click_row, open_by_mouse, pick, prepare, row_of, scroll_to_row, use_last_tab)
from browser_edge import Edge
from browser_key_presses import press_to_next, repeat_until
from browser_menu import FIRST_ROW, tab_at
from browser_page import AREA_IN_REACH, SHIFT, WHEEL_DISTANCE, Page, shown
from browser_phone import CONTROL_FAULTS, OPEN_LIST
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from cases.window_edge import UNDOCK
from desktop.least_window import LEAST_SIZE, START_SIZE

# How many rows the menu has.
ROWS = 14

# What a screen reader tells of a tab at the left edge.
LEFT_TEXT = "Docked at the left edge of the window"

# How far inside a control its start and its end are looked for, in CSS pixels.
END_DEPTH = 4

# The part of the window with the tabs.
TAB_STRIP = ".tab-strip"

# Whether a tab has the focus.
TAB_FOCUSED = "document.activeElement.matches('.tab')"

# The places of the pages in percent of the page area: the docked page at the left and the middle beside it, the docked
# page at the bottom and the middle above it.
LEFT, BESIDE_LEFT = [0, 0, 33, 100], [33, 0, 67, 100]
BOTTOM, ABOVE_BOTTOM = [0, 67, 100, 33], [0, 0, 100, 67]

# A tab whose page does not show.
HIDDEN = [None, None, False, False]

# The states of the tabs while the page in use shows alone: the first tab docked at the left with the page of the last
# tab in use and with its own, and the first tab back in the middle.
LAST_ALONE = [[Edge.LEFT, None, False, False], HIDDEN, [None, WHOLE, True, True]]
DOCKED_ALONE = [[Edge.LEFT, WHOLE, True, True], HIDDEN, HIDDEN]
FIRST_IN_MIDDLE = [[None, WHOLE, True, True], HIDDEN, HIDDEN]

# The states of the tabs while the first one is docked at the left beside the last one: with the page of the last tab in
# use, and with its own.
LAST_BESIDE_DOCKED = [[Edge.LEFT, LEFT, False, False], HIDDEN, [None, BESIDE_LEFT, True, True]]
DOCKED_BESIDE_LAST = [[Edge.LEFT, LEFT, True, True], HIDDEN, [None, BESIDE_LEFT, False, False]]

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
    const scrollBack = {NOTE_SCROLL_PLACES}([{APP_WINDOW}, page]);
    const controls = [...page.querySelectorAll(':is(button, input){NOT_IN_HIDDEN}')];
    const missed = controls.flatMap(control => ['start', 'end'].filter(block => {{
        control.scrollIntoView({{ block }});
        const {{ left, right, top, bottom }} = control.getBoundingClientRect();
        const down = block === 'start' ? top + {END_DEPTH} : bottom - {END_DEPTH};
        return !control.contains(document.elementFromPoint((left + right) / 2, down));
    }}).map(block => `${{control.ariaLabel ?? control.textContent}}, ${{block}}`));
    scrollBack();
    return missed;
}})()"""


# Opens the menu of the first tab by the event that Chromium sends the page when a finger rests on the tab. The check
# sends the event itself, because the emulated finger of Chromium never counts as one that rests.
def open_by_finger(page):
    page.value(f"""(tab => {{
        const {{ left, top, width, height }} = tab.getBoundingClientRect();
        tab.dispatchEvent(new PointerEvent('contextmenu', {{ bubbles: true, cancelable: true, pointerType: 'touch',
            clientX: left + width / 2, clientY: top + height / 2 }}));
    }})({shown(page, tab_at(0))})""")
    page.wait_for(MENU_HAS_FOCUS, True)


# Scrolls the open menu by a finger until the row of the name is in reach, and taps the row.
def tap_row(page, name):
    scroll_to_row(page, name, lambda: page.swipe_up(MENU))
    page.tap_element(row_of(name))


# What the mouse and a finger each do in their own way: open the menu of the first tab, pick the row of a name in it and
# press an element.
@dataclass(frozen=True)
class _Hand:
    open_menu: Callable[[Page], None]
    pick_row: Callable[[Page, str], None]
    press: Callable[[Page, str], None]


MOUSE = _Hand(open_by_mouse, click_row, Page.click_element)
FINGER = _Hand(open_by_finger, tap_row, Page.tap_element)


# Opens the menu of the tab with the focus by the keyboard.
def open_by_keys(page):
    page.press_key("F10", SHIFT)
    page.wait_for(FOCUSED_ROW, FIRST_ROW)


# Goes back to the closest tab before the control with the focus by the keyboard.
def go_to_tabs(page):
    repeat_until(page, TAB_FOCUSED, lambda: press_to_next(page, "Tab", SHIFT))


# Opens the menu of the tab with the focus by the keyboard, moves down to the row of the name and presses Enter.
def press_row(page, name):
    open_by_keys(page)
    repeat_until(page, f"document.activeElement.textContent === {json.dumps(name)}",
        lambda: press_to_next(page, "ArrowDown"))
    page.wait_for(FOCUSED_ROW, name)
    page.press_key("Enter")


# Docks the first tab by the mouse at the left and then at the bottom edge, brings its page into use by a click, uses
# the page in the middle again and brings the first tab back.
def check_mouse(page, results, state):
    pick(page, 0, DOCK_LEFT)
    results.check_value(page, f"Tab docked at the left by the mouse {state}", DOCKS, LAST_BESIDE_DOCKED)
    pick(page, 0, DOCK_BOTTOM)
    results.check_value(page, f"Docked tab moved to the bottom by the mouse {state}", DOCKS,
        [[Edge.BOTTOM, BOTTOM, False, False], HIDDEN, [None, ABOVE_BOTTOM, True, True]])
    page.click_element(shown(page, f"{BOX_OF}({tab_at(0)})"))
    results.check_value(page, f"Docked page in use after a click {state}", DOCKS,
        [[Edge.BOTTOM, BOTTOM, True, True], HIDDEN, [None, ABOVE_BOTTOM, False, False]])
    results.check_value(page, f"Focus in the clicked box {state}", is_focused(f"{BOX_OF}({tab_at(0)})"), True)
    use_last_tab(page)
    pick(page, 0, UNDOCK)
    results.check_value(page, f"Tab brought back by the mouse {state}", DOCKS, FIRST_IN_MIDDLE)


# Moves the focus from the search box to the first tab, docks it, goes on into its page and brings the tab back, all by
# the keyboard. In a small window, which shows the page in use alone, Enter first selects the docked tab.
def check_keyboard(page, results, state, is_small=False):
    page.value(f"{BOX_OF}({tab_at(TABS - 1)}).focus()")
    go_to_tabs(page)
    page.press_key("ArrowRight")
    results.check_value(page, f"Focus on the first tab by the keyboard {state}", is_focused(tab_at(0)), True)
    press_row(page, DOCK_LEFT)
    docked, middle = (None, WHOLE) if is_small else (LEFT, BESIDE_LEFT)
    results.check_value(page, f"Tab docked by the keyboard {state}", DOCKS,
        [[Edge.LEFT, docked, False, False], HIDDEN, [None, middle, True, False]])
    results.check_value(page, f"Focus back on the docked tab {state}", is_focused(tab_at(0)), True)

    if is_small:
        page.press_key("Enter")
        page.area_of(f"{PAGE_OF}({tab_at(0)})")
        docked, middle = WHOLE, None

    repeat_until(page, is_focused(f"{BOX_OF}({tab_at(0)})"), lambda: press_to_next(page, "Tab"))
    results.check_value(page, f"Docked page in use after the Tab key {state}", DOCKS,
        [[Edge.LEFT, docked, True, True], HIDDEN, [None, middle, False, False]])
    go_to_tabs(page)
    press_row(page, UNDOCK)
    results.check_value(page, f"Tab brought back by the keyboard {state}", DOCKS,
        [[None, WHOLE, True, False], HIDDEN, HIDDEN])


# Checks that the keyboard, the mouse and the window itself show each row of the menu of the first tab whole. The page
# in use, that of the last tab, has the focus in the end.
def check_rows(page, results, state):
    page.value(f"{tab_at(0)}.focus({{ focusVisible: true }})")
    open_by_keys(page)
    names = page.value(f"[...{MENU}.querySelectorAll('button')].map(row => row.textContent)")
    seen = []

    for name in names:
        seen.append(page.waits_for(FOCUSED_ROW, name))
        page.press_key("ArrowDown")

    results.check(f"Each row in reach of the keyboard {state}", len(names) == ROWS and all(seen),
        f"the rows {names} showed whole with the focus: {seen}")
    page.save_screenshot(f"Tab-menu-{state}")
    results.check_value(page, f"Rows whole {state}", f"[{CONTROL_FAULTS}({json.dumps(OPEN_LIST)}), {CUT_TEXTS}]",
        [[], []])
    page.turn_wheel(page.area_of(MENU).center, -WHEEL_DISTANCE)
    results.check_value(page, f"First row after the wheel {state}", f"{AREA_IN_REACH}({row_of(names[0])}) !== null",
        True)
    page.turn_wheel(page.area_of(MENU).center, WHEEL_DISTANCE)
    results.check_value(page, f"Last row after the wheel {state}", f"{AREA_IN_REACH}({row_of(names[-1])}) !== null",
        True)
    close_menu(page)
    page.value(f"{BOX_OF}({tab_at(TABS - 1)}).focus()")


# Docks the first tab by the hand in a small window, which goes on to show the page in use alone, brings the docked page
# into use by its tab and brings the tab back. Each control and text can be reached and read meanwhile.
def check_alone(page, results, hand, state):
    hand.open_menu(page)
    hand.pick_row(page, DOCK_LEFT)
    results.check_value(page, f"Page in use alone after another one docked {state}", DOCKS, LAST_ALONE)
    hand.press(page, shown(page, tab_at(0)))
    results.check_value(page, f"Docked page alone after a press on its tab {state}", DOCKS, DOCKED_ALONE)
    page.save_screenshot(f"Docked-page-alone-{state}")
    results.check_value(page, f"Controls beside a docked page {state}",
        f"[{CONTROL_FAULTS}('{TAB_STRIP}'), {ENDS_OUT_OF_REACH}]", [[], []])
    results.check_value(page, f"Texts beside a docked page {state}", CUT_TEXTS, [])
    hand.open_menu(page)
    hand.pick_row(page, UNDOCK)
    results.check_value(page, f"Tab brought back {state}", DOCKS, FIRST_IN_MIDDLE)


# Checks what a screen reader tells of the docked tab.
def check_told(page, results):
    told = sorted(node.get("description", {}).get("value", "") for node in page.nodes_of("tab"))
    results.check("A screen reader tells the edge of the docked tab alone", told == ["", "", LEFT_TEXT],
        f"it tells of the tabs {told}")


# Checks the marks of the docked tab and the rows of its menu in a contrast theme.
def check_contrast_theme(page, results):
    state = "in a contrast theme"
    page.emulate_contrast_theme(True)
    check_looks(page, results, state)
    check_rows(page, results, state)
    page.emulate_contrast_theme(False)


# Docks the first tab, checks how it differs from the others for a screen reader, in the colors of the app and in a
# contrast theme, and brings it back.
def check_docked_mark(page, results):
    pick(page, 0, DOCK_LEFT)
    use_last_tab(page)
    check_told(page, results)
    check_looks(page, results, "in the colors of the app")
    check_contrast_theme(page, results)
    pick(page, 0, UNDOCK)
    use_last_tab(page)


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
    pick(page, 0, DOCK_LEFT)
    page.wait_for(DOCKS, DOCKED_ALONE)
    page.set_text_size(STANDARD)
    page.set_size()
    results.check_value(page, "Pages at their places again in a window that grew", DOCKS, DOCKED_BESIDE_LAST)


# Runs the checks of the mouse and of the keyboard on the page once the app runs.
def check_docked_tabs(page, results):
    prepare(page)
    state = "in a wide window"
    check_mouse(page, results, state)
    use_last_tab(page)
    check_keyboard(page, results, state)
    use_last_tab(page)
    check_docked_mark(page, results)
    check_least_window(page, results)


# Docks the first tab by a finger, which scrolls its menu and taps a row, brings its page into use by a tap and brings
# the tab back.
def check_finger(page, results, state):
    open_by_finger(page)
    tap_row(page, DOCK_LEFT)
    results.check_value(page, f"Tab docked by a finger {state}", DOCKS, LAST_BESIDE_DOCKED)
    page.tap_element(shown(page, f"{BOX_OF}({tab_at(0)})"))
    results.check_value(page, f"Docked page in use after a tap {state}", DOCKS, DOCKED_BESIDE_LAST)
    page.tap_element(shown(page, tab_at(TABS - 1)))
    open_by_finger(page)
    tap_row(page, UNDOCK)
    results.check_value(page, f"Tab brought back by a finger {state}", DOCKS, FIRST_IN_MIDDLE)


# Runs the checks of a finger on the page once the app runs, in the first window of the desktop app and in the least one
# with the large text.
def check_docked_tabs_by_finger(page, results):
    prepare(page)
    page.set_size(*START_SIZE)
    check_finger(page, results, "in the first window of the desktop app")
    page.tap_element(shown(page, tab_at(TABS - 1)))
    page.set_text_size(LARGE)
    page.set_size(*LEAST_SIZE)
    check_alone(page, results, FINGER, "by a finger in the least window with large text")
