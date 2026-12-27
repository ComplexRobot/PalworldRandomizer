# The docked tabs as several files of the browser checks read and use them: the three tabs of a case, the places of
# their pages, the look of the marks, and how the mouse picks a row in the menu of a tab.
import json

from browser_app import APP_WINDOW, MENU, NO_MENU, PAGE_AREA, TOLERANCE, is_focused, start_with_focus
from browser_contrast import LINE_CONTRAST, NUMBERS_OF, contrast_of
from browser_key_presses import repeat_until
from browser_menu import tab_at
from browser_page import AREA_IN_REACH, NEXT_DRAWN, RIGHT_BUTTON, shown
from browser_strip_layout import add_tabs
from cases.window_edge import DOCK_ROWS, WindowEdge

# How many tabs each case has.
TABS = 3

# The rows of the menu of a tab that several files pick.
DOCK_LEFT = DOCK_ROWS[WindowEdge.LEFT]
DOCK_BOTTOM = DOCK_ROWS[WindowEdge.BOTTOM]
CLOSE_TAB = "Close tab"

# How far the wheel turns each time until the row that the check looks for comes, in CSS pixels.
WHEEL_STEP = 100

# Whether a menu is open and has the focus.
MENU_HAS_FOCUS = f"{MENU} !== null && {MENU}.contains(document.activeElement)"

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

# The page of the tab, and its search box.
PAGE_OF = "(tab => document.querySelector(`[role=\"tabpanel\"][aria-labelledby=\"${tab.id}\"]`))"
BOX_OF = f"(tab => {PAGE_OF}(tab).querySelector('.search-box'))"

# The list of the borders between the pages, without those between the parts of a page.
PAGE_BORDERS = "[...document.querySelectorAll('.page-area > .docked-borders > .docked-border')]"

# For each tab the edge that its mark tells or null, the left, the top, the width and the height of its page in percent
# of the page area or null while the page does not show, whether the tab is the selected one, and whether the focus is
# in its page. A page that ends before a border counts up to the end of this border.
DOCKS = f"""(() => {{
    const area = {PAGE_AREA}.getBoundingClientRect();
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

# The place of a page that fills the page area, in percent of it.
WHOLE = [0, 0, 100, 100]

# The selector of the page in use with the frame around it.
IN_USE = ".page-place[data-in-use=\"true\"]"

# The colors of the line at the top of the page of the first tab and of that of the last one, of the mark of the first
# tab, and of the backgrounds of the window and of that tab, each as red, green and blue.
LOOKS = f"""(() => {{
    const colorOf = (part, name) => {NUMBERS_OF}(getComputedStyle(part)[name]).slice(0, 3);
    const [first, last] = [{tab_at(0)}, {tab_at(TABS - 1)}];
    return [...[first, last].map(tab => colorOf({PAGE_OF}(tab).parentElement, 'borderTopColor')),
        colorOf(first.querySelector('.docked-mark'), 'borderLeftColor'),
        colorOf({APP_WINDOW}, 'backgroundColor'), colorOf(first, 'backgroundColor')];
}})()"""


# The row of the open menu with the name, or undefined.
def row_of(name):
    return f"[...{MENU}?.querySelectorAll('button') ?? []].find(row => row.textContent === {json.dumps(name)})"


# Brings the tab at the place into use by a click.
def use_tab(page, place):
    page.click_element(shown(page, tab_at(place)))
    page.wait_for(f"{tab_at(place)}.ariaSelected", "true")


# Brings the last tab into use by a click.
def use_last_tab(page):
    use_tab(page, TABS - 1)


# Opens the menu of the tab at the place, by default the first one, by the mouse.
def open_by_mouse(page, place=0):
    page.click_element(shown(page, tab_at(place)), RIGHT_BUTTON)
    page.wait_for(MENU_HAS_FOCUS, True)
    page.value(NEXT_DRAWN)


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


# Picks the row of the name in the menu of the tab at the place by the mouse, and waits until the menu is closed.
def pick(page, place, name):
    open_by_mouse(page, place)
    click_row(page, name)
    page.wait_for(NO_MENU, True)


# Checks that the line of the page in use, the last one, stands out from that of the other page and from the background,
# and the mark of the docked tab from its tab.
def check_looks(page, results, state):
    page.save_screenshot(f"Docked-tab-{state}")
    other_line, used_line, mark, window, tab = page.value(LOOKS)
    stands_out = min(contrast_of(used_line, color) for color in (other_line, window)) >= LINE_CONTRAST
    results.check(f"Line of the page in use {state}", stands_out,
        f"the line is {used_line}, that of the other page {other_line} and the background {window}")
    results.check(f"Mark of the docked tab {state}", contrast_of(mark, tab) >= LINE_CONTRAST,
        f"the mark is {mark}, and the background {tab}")


# Starts the app and gives it the tabs. The last one is in use.
def prepare(page):
    start_with_focus(page)
    add_tabs(page, TABS)
    page.wait_for(is_focused(f"{BOX_OF}({tab_at(TABS - 1)})"), True)
