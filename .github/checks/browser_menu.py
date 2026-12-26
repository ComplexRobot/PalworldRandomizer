# The checks of the context menu of the tab strip in a real browser, for browser_subpath.py, on a page with one tab: its
# place, how the mouse and the keyboard open it, the frame of its rows, and that no menu of the browser shows with it.
from browser_app import SEARCH_BOX, TOLERANCE, wait_for_start
from browser_history import RIGHT_CLICKS, WATCH_RIGHT_CLICKS
from browser_page import PAGE_HEIGHT, PAGE_WIDTH, RIGHT_BUTTON, SHIFT
from browser_strip_layout import STRIP_LIST, add_tabs, layout_of
from cases.geometry import contains, right
from desktop.least_window import LEAST_SIZE
from driver.point import Point

# How many tabs the checks open, which take more than one row of the least window.
TABS = 5

# How much lower than the menu the lowest window is, in CSS pixels.
MISSING_HEIGHT = 60

# The open menu or null, the place of the entry that it lights, and whether it scrolls.
MENU = "document.querySelector('[role=\"menu\"]:popover-open')"
LIT = f"[...{STRIP_LIST}.children].findIndex(entry => entry.matches('[data-menu-open]'))"
MENU_SCROLLS = f"(menu => menu.scrollHeight > menu.clientHeight)({MENU})"

# The texts of what wears the frame of the keyboard among the open menu and its rows.
FRAMED = """[...document.querySelectorAll('.pop-up:popover-open, .pop-up:popover-open > button')]
    .filter(part => getComputedStyle(part).outlineStyle !== 'none').map(part => part.textContent)"""


# The tab at the place.
def tab_at(place):
    return f"document.querySelectorAll('.tab')[{place}]"


# Whether the menu is closed and the focus on the element.
def is_back_on(element):
    return f"{MENU} === null && document.activeElement === {element}"


# Right-clicks at the point and checks under the name that the menu of the entry at the place opens there, or before
# the point as far as the window of the size needs to show it whole, and that nothing in it wears a frame.
def open_menu(page, results, name, point, place, size):
    page.click(point, RIGHT_BUTTON)
    lit = f"document.activeElement === {MENU} && {FRAMED}.length === 0 ? {LIT} : null"
    results.check_value(page, f"{name}: its entry has the menu, and the menu the focus without a frame", lit, place)
    menu = page.area_of(MENU)
    width, height = size
    left, top = min(point.left, width - menu.width), min(point.top, height - menu.height)
    results.check(name, max(abs(menu.left - left), abs(menu.top - top)) <= TOLERANCE and left >= 0 and top >= 0,
        f"the menu is at {menu} after a right-click at {point} in a window of {size}")


# Checks the menu of the first tab and then that of the last, which the first menu leaves clear, from the search box.
def check_mouse(page, results):
    size = (PAGE_WIDTH, PAGE_HEIGHT)
    page.value(f"{SEARCH_BOX}.focus()")
    open_menu(page, results, "The menu opens at the pointer", page.area_of(tab_at(0)).center, 0, size)
    page.press_key("ArrowDown")
    results.check_value(page, "Down marks the first row", FRAMED, ["New tab"])
    last = page.area_of(tab_at(TABS - 1)).center
    open_menu(page, results, "A right-click on another tab opens its menu", last, TABS - 1, size)
    page.press_key("ArrowUp")
    results.check_value(page, "Up marks the last row", FRAMED, ["Reopen closed tab"])
    page.press_key("Escape")
    results.check_value(page, "Escape closes the menu and gives the focus back", is_back_on(SEARCH_BOX), True)
    page.click(last, RIGHT_BUTTON)
    page.wait_for(f"{MENU} !== null", True)
    page.press_key("Escape")
    results.check_value(page, "A key right after the menu opens goes to the menu", is_back_on(SEARCH_BOX), True)


# Checks the menu that the keyboard opens on the first tab.
def check_keyboard(page, results):
    page.value(f"{tab_at(0)}.focus({{ focusVisible: true }})")
    tab = page.area_of(tab_at(0))
    page.press_key("F10", SHIFT)
    results.check_value(page, "Shift+F10 opens the menu with its first row marked", FRAMED, ["New tab"])
    menu = page.area_of(MENU)
    results.check("The keyboard opens the menu at the tab", contains(tab, Point(menu.left, menu.top)),
        f"the menu is at {menu}, and the tab at {tab}")
    page.press_key("Escape")
    results.check_value(page, "Escape gives the focus back to the tab", is_back_on(tab_at(0)), True)


# Checks that the menu stays in the least window at its right edge, and that it scrolls in a window lower than it.
def check_least_window(page, results):
    width, height = LEAST_SIZE
    page.set_size(width, height)
    entries = layout_of(page).entries[:-1]
    place = max(range(len(entries)), key=lambda index: right(entries[index]))
    point = Point(right(entries[place]) - 1, entries[place].center.top)
    open_menu(page, results, "The menu stays in the least window", point, place, LEAST_SIZE)
    lower = (width, int(page.area_of(MENU).height) - MISSING_HEIGHT)
    page.press_key("Escape")
    page.set_size(*lower)
    open_menu(page, results, "A menu higher than the window fits into it", point, place, lower)
    results.check_value(page, "A menu higher than the window scrolls", MENU_SCROLLS, True)


# Runs every check of this file on the page once the app runs.
def check_menu(page, results):
    wait_for_start(page)
    page.emulate_focus()
    page.value(WATCH_RIGHT_CLICKS)
    add_tabs(page, TABS)
    check_mouse(page, results)
    check_keyboard(page, results)
    check_least_window(page, results)
    results.check_value(page, "No menu of the browser on the tabs", RIGHT_CLICKS, [True] * 6)
