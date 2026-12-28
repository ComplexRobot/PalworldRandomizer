# The checks of the drag that docks a tab in a real browser, for browser_subpath.py: a drag out of the strip to each
# edge of the pages and back to the middle, by the mouse and by a finger, in a wide window and in the least window of
# the desktop app, which shows the page of the dragged tab alone, also with a text size of 200 percent, a contrast theme
# and more rows of tabs than fit, what ends a drag without docking, and that the page under the pointer is left alone.
# They run on a page with one tab, and read where the highlighted area lies during a drag and where the page lies after
# it. browser_drag_contents.py checks that the pages keep what they hold.
import time
from itertools import product

from browser_app import APP_WINDOW, PAGE_AREA, SETTLE_SECONDS, TOLERANCE, page_button, start_with_focus
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_docked_parts import IN_USE
from browser_drop_area import DROP_AREA, NO_AREA, check_highlight
from browser_edge import Edge
from browser_finger import SIDEWAYS, Finger
from browser_menu import tab_at
from browser_mouse import Mouse
from browser_panel_parts import BORDER_WIDTH, LEAST_HEIGHT, LEAST_WIDTH, PAGE, TEXT_SIZE
from browser_panel_places import is_same
from browser_strip_layout import BEFORE_THE_MIDDLE, NAME_ENTRIES, NAMES, SELECTED, add_tabs, halfway_down
from browser_tab_drops import DOCKED_EDGE, EVERY_PLACE, NEAR_EDGE, drag_over_pages, drop_point, place_name, window_size
from browser_text_size import LARGE, STANDARD
from cases.geometry import bottom, right
from cases.new_tab_page import NEW_TAB
from desktop.least_window import LEAST_SIZE
from driver.point import Point
from driver.rectangle import Rectangle

# How many tabs the checks use in a wide window, and how many in the least one, whose rows are higher
# than it at a text size of 200 percent.
FEW_TABS = 3
MANY_TABS = 8

# The share of the pages that a docked page gets.
DOCKED_SHARE = 1 / 3

# The page in use with the frame around it.
PAGE_IN_USE = f"document.querySelector('{IN_USE}')"

# The height of the window below its buttons, under which it scrolls no page.
PAGE_ROOM = f"innerHeight - (Number.parseFloat(getComputedStyle({APP_WINDOW}).scrollPaddingTop) || 0)"

# How many pages show.
SHOWN_PAGES = "[...document.querySelectorAll('.page-place')].filter(page => page.getClientRects().length > 0).length"

# The titles of the tabs, and the marked text of the page.
TITLES = "[...document.querySelectorAll('.tab-title')].map(title => title.textContent)"
MARKED_TEXT = "String(getSelection())"


# Whether the highlighted area lies at the place among the pages that a tab at the edge gets, or in the middle without
# one and in a window that shows the page alone, as an expression. A docked page gets DOCKED_SHARE of the pages, but at
# least the least size of a part, and one at the left or at the top ends before the border.
def is_at_edge(edge, is_alone):
    place = "Middle" if edge is None or is_alone else edge
    return f"""(([area, pages]) => {{
        const [border, rem] = [{BORDER_WIDTH}, {TEXT_SIZE}];
        const across = Math.max(pages.width * {DOCKED_SHARE}, {LEAST_WIDTH} * rem);
        const down = Math.max(pages.height * {DOCKED_SHARE}, {LEAST_HEIGHT} * rem);
        const [left, top, width, height] = {{
            Left: [0, 0, across - border, pages.height], Right: [pages.width - across, 0, across, pages.height],
            Top: [0, 0, pages.width, down - border], Bottom: [0, pages.height - down, pages.width, down],
            Middle: [0, 0, pages.width, pages.height],
        }}.{place};
        return area !== undefined && [area.left - pages.left - left, area.top - pages.top - top, area.width - width,
            area.height - height].every(distance => Math.abs(distance) <= {TOLERANCE});
    }})([{DROP_AREA}, {PAGE_AREA}].map(element => element?.getBoundingClientRect()))"""


# Whether the window shows the whole area, or its middle when the pages are higher than the room below the buttons of
# the window. The window then shows the top of the pages, as it does when the user selects a tab.
def is_shown(page, area, pages):
    width, height = window_size(page)
    lowest = bottom(area) if pages.height <= page.value(PAGE_ROOM) else area.center.top
    return min(area.left, area.top) >= -TOLERANCE and right(area) <= width + TOLERANCE and lowest <= height + TOLERANCE


# Drags the tab at the place to the edge, or to the middle without one, and checks under the name that the highlighted
# area shows in the window at the place that the page of the tab has after the release, that nothing was docked before
# it, and that the tabs keep their order. In a window that is too small for two pages, the page then shows alone. The
# page is measured before a finger loses its touch screen, on which the borders are wider.
def check_drop(page, results, hand, place, edge, name, is_alone=False):
    before, names = page.value(DOCKED_EDGE), page.value(NAMES)

    with hand.screen():
        drag_over_pages(page, hand, place, edge)
        reached = page.waits_for(is_at_edge(edge, is_alone), True)
        shown, pages = page.area_of(DROP_AREA), page.area_of(PAGE_AREA)
        during = page.value(DOCKED_EDGE)
        page.save_screenshot(f"Tab-drag-{name}")
        hand.release()
        page.wait_for(NO_AREA, True)
        after = page.area_of(PAGE_IN_USE)

    results.check_value(page, f"{name}: the edge and the place in the strip, and the pages that show",
        f"[{DOCKED_EDGE}, {SELECTED}, {SHOWN_PAGES}]", [edge, place, 1 if is_alone or edge is None else 2])
    results.check(f"{name}: the highlighted area shows the place", reached and during == before
        and is_shown(page, shown, pages) and is_same_place(page, shown, pages, after),
        f"the area was at {shown} among the pages at {pages}, the page is at {after}, and the tab was docked at "
        f"{during} during the drag and at {before} before it")
    results.check_value(page, f"{name}: the order of the tabs", NAMES, names)


# Whether the page in use lies among the pages where the area did, also when the window has scrolled in between.
def is_same_place(page, shown, pages, after):
    now = page.area_of(PAGE_AREA)
    expected = Rectangle(shown.left + now.left - pages.left, shown.top + now.top - pages.top, shown.width, shown.height)
    return (now.width, now.height) == (pages.width, pages.height) and is_same(expected, after)


# Drags the last tab by the mouse over the first one, with the button still down, and returns whether it takes the first
# place.
def drag_to_first(page, mouse):
    last = FEW_TABS - 1
    mouse.press(page.area_of(tab_at(last)).center)
    mouse.move(halfway_down(page.area_of(tab_at(0)), BEFORE_THE_MIDDLE))
    return page.waits_for(NAMES, [last, *range(last), FEW_TABS])


# Drags the last tab by the mouse across the first one, which reorders the tabs, to each edge and to the middle, and
# checks that the tab goes back to its place on the way. Then drags it straight to each edge and to the middle, and
# checks each drop.
def check_mouse(page, results):
    last = FEW_TABS - 1
    page.value(NAME_ENTRIES)
    names = page.value(NAMES)
    mouse = Mouse(page)

    for edge in EVERY_PLACE:
        reordered = drag_to_first(page, mouse)
        mouse.move(drop_point(page, edge))
        back = page.waits_for(NAMES, names)
        mouse.release()
        results.check(f"A tab goes back to its place on the way to {place_name(edge)}", reordered and back,
            f"it was first over the first tab: {reordered}, and the entries are {page.value(NAMES)}")
        results.check_value(page, f"A tab dragged across the strip to {place_name(edge)}", DOCKED_EDGE, edge)

    for edge in EVERY_PLACE:
        check_drop(page, results, mouse, last, edge, f"The mouse drags a tab to {place_name(edge)}")


# Checks under the name that the drag has ended without docking: no area, the tabs in their order, and no tab docked,
# also after the pointer moves on and the button comes up.
def check_nothing_docked(page, results, mouse, name, names):
    ended = page.waits_for(NO_AREA, True)
    mouse.move(drop_point(page, Edge.RIGHT))
    mouse.release()
    time.sleep(SETTLE_SECONDS)
    state = page.value(f"[{NO_AREA}, {DOCKED_EDGE}, {NAMES}]")
    results.check(name, ended and state == [True, None, names],
        f"the area went: {ended}, and no area, the edge and the entries are then {state}")


# Checks that Escape, over the pages and over the strip, and a window that loses the focus end a drag, and that a
# release outside the window docks nothing.
def check_ends(page, results):
    names = page.value(NAMES)
    last = FEW_TABS - 1
    mouse = Mouse(page)
    drag_over_pages(page, mouse, last, Edge.LEFT)
    page.press_key("Escape")
    check_nothing_docked(page, results, mouse, "Escape over the pages docks nothing", names)
    reordered = drag_to_first(page, mouse)
    page.press_key("Escape")
    back = page.waits_for(NAMES, names)
    results.check("Escape over the strip puts the tab back", reordered and back,
        f"the tab was the first one: {reordered}, and the entries are {page.value(NAMES)}")
    check_nothing_docked(page, results, mouse, "Escape over the strip ends the drag", names)
    drag_over_pages(page, mouse, last, Edge.LEFT)
    page.value("dispatchEvent(new Event('blur'))")
    check_nothing_docked(page, results, mouse, "A window that loses the focus docks nothing", names)
    drag_over_pages(page, mouse, last, Edge.LEFT)
    mouse.move(Point(-NEAR_EDGE, drop_point(page, Edge.LEFT).top))
    page.wait_for(NO_AREA, True)
    mouse.release()
    results.check_value(page, "A release outside the window docks nothing", f"[{DOCKED_EDGE}, {NAMES}]", [None, names])


# Checks that a release over a button of the page does not click it, and that the drag marks no text of the page.
def check_page_below(page, results, hand):
    page.click_element(tab_at(FEW_TABS - 1))
    page.value("getSelection().removeAllRanges()")
    button = page.area_of(page_button(PAGE)).center

    with hand.screen():
        hand.press(page.area_of(tab_at(FEW_TABS - 1)).center)
        hand.move(button)
        page.area_of(DROP_AREA)
        hand.release()

    page.wait_for(NO_AREA, True)
    time.sleep(SETTLE_SECONDS)
    titles, marked = page.value(f"[{TITLES}, {MARKED_TEXT}]")
    results.check(f"A drag by {hand.name} clicks and marks nothing in the page",
        titles == [NEW_TAB] * FEW_TABS and marked == "", f"the tabs are {titles}, and the marked text is {marked!r}")


# Drags a tab to each edge and to the middle in the least window of the desktop app in a contrast theme, by the mouse
# and by a finger, at the usual text size and at one of 200 percent, at which the tabs are higher than the window.
def check_least_window(page, results):
    show_window(page, DRAWN_BUTTONS)
    page.set_size(*LEAST_SIZE)
    page.emulate_contrast_theme(True)
    add_tabs(page, MANY_TABS)
    page.value(NAME_ENTRIES)
    mouse = Mouse(page)

    for size, hand, edge in product((STANDARD, LARGE), (mouse, Finger(page, SIDEWAYS)), EVERY_PLACE):
        page.set_text_size(size)
        check_drop(page, results, hand, 0, edge,
            f"In the least window at a text size of {size} pixels {hand.name} drags a tab to {place_name(edge)}",
            True)

    drag_over_pages(page, mouse, 0, Edge.LEFT)
    check_highlight(page, results, "The highlighted area in a contrast theme")
    page.press_key("Escape")
    mouse.release()


# Drags a tab to both sides and to the middle in a wide window with a text size of 200 percent and a contrast theme,
# which still has room for two pages beside each other.
def check_large_text(page, results):
    page.set_text_size(LARGE)
    page.emulate_contrast_theme(True)

    for edge in (Edge.LEFT, Edge.RIGHT, None):
        check_drop(page, results, Mouse(page), 0, edge,
            f"With large text the mouse drags a tab to {place_name(edge)}")


# Runs every check of this file on the page once the app runs.
def check_tab_drag(page, results):
    start_with_focus(page)
    add_tabs(page, FEW_TABS)
    check_mouse(page, results)
    check_ends(page, results)
    mouse, finger = Mouse(page), Finger(page, SIDEWAYS)

    for hand in (mouse, finger):
        check_page_below(page, results, hand)

    for edge in EVERY_PLACE:
        check_drop(page, results, finger, 0, edge, f"A finger drags a tab to {place_name(edge)}")

    check_large_text(page, results)
    check_least_window(page, results)
