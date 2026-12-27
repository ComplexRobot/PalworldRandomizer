# The checks of the drag that docks a tab in a real browser, for browser_subpath.py: a drag out of the strip to each
# edge of the pages and back to the middle, by the mouse and by a finger, in a wide window and in the least window of
# the desktop app, which shows the page of the dragged tab alone, also with a text size of 200 percent, a contrast theme
# and more rows of tabs than fit, what ends a drag without docking, and that the page under the pointer is left alone.
# They run on a page with one tab, and read where the highlighted area lies during a drag and where the page lies after
# it. browser_drag_contents.py checks that the pages keep what they hold.
import contextlib
import time
from itertools import product

from browser_app import APP_WINDOW, DOWN, PAGE_AREA, TOLERANCE, page_button, wait_for_start
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_menu import tab_at
from browser_strip_layout import (BEFORE_THE_MIDDLE, NAME_ENTRIES, NAMES, SELECTED, STRIP, STRIP_LIST, add_tabs,
    halfway_down)
from browser_text_size import LARGE, STANDARD
from cases.geometry import bottom, right
from cases.new_tab_page import NEW_TAB, PAGES
from desktop.least_window import LEAST_SIZE
from driver.point import Point

# How many tabs the checks use in a wide window, and how many in the least one, whose rows are higher
# than it at a text size of 200 percent.
FEW_TABS = 3
MANY_TABS = 8

# The edges in the order in which the checks dock a tab there.
EDGES = ("Left", "Right", "Top", "Bottom")

# The distance from an edge at which a release docks a tab there, the most distance that belongs to an edge and the
# share of the room below the strip that does, in CSS pixels, and how far a finger moves sideways before it goes down.
NEAR_EDGE = 5
MOST_DEPTH = 96
EDGE_SHARE = 1 / 3
SIDEWAYS = 40

# The least width and height of a page beside others, in rem.
LEAST_PAGE = (20, 10)

# The seconds after which a release that has to change nothing would have changed something.
SETTLE_SECONDS = 0.5

# The highlighted area, the page in use with the frame around it, and the edge that the selected tab shows, or null.
DROP_AREA = "document.querySelector('.drop-area')"
PAGE_IN_USE = "document.querySelector('.page-place[data-in-use=\"true\"]')"
DOCKED_EDGE = f"{STRIP_LIST}.querySelector('[aria-selected=\"true\"] .docked-mark')?.dataset.edge ?? null"

# The height of the window below its buttons, under which it scrolls no page.
PAGE_ROOM = f"innerHeight - (Number.parseFloat(getComputedStyle({APP_WINDOW}).scrollPaddingTop) || 0)"

# How many pages show.
SHOWN_PAGES = "[...document.querySelectorAll('.page-place')].filter(page => page.getClientRects().length > 0).length"

# Whether no area is highlighted.
NO_AREA = f"{DROP_AREA} === null"

# The titles of the tabs, and the marked text of the page.
TITLES = "[...document.querySelectorAll('.tab-title')].map(title => title.textContent)"
MARKED_TEXT = "String(getSelection())"

# Whether the highlighted area has a line in the color that a contrast theme gives to what is marked.
IS_HIGHLIGHTED = f"""(area => {{
    const probe = document.createElement('div');
    probe.style.color = 'Highlight';
    document.body.append(probe);
    const {{ color }} = getComputedStyle(probe);
    probe.remove();
    const {{ borderTopColor, borderTopStyle, borderTopWidth }} = getComputedStyle(area);
    return [borderTopColor === color, borderTopStyle, Number.parseFloat(borderTopWidth) > 1];
}})({DROP_AREA})"""


# The mouse as what drags a tab.
class Mouse:
    name = "the mouse"

    # Drags on the page.
    def __init__(self, page):
        self._page = page
        self._point = None

    # The state of the browser during a drag, which the mouse leaves as it is.
    def screen(self):
        return contextlib.nullcontext()

    # Presses the left button at the point.
    def press(self, point):
        self._page.press(point)
        self._point = point

    # Moves to the point with the button down.
    def move(self, point):
        self._page.drag(point)
        self._point = point

    # Releases the button.
    def release(self):
        self._page.release(self._point)


# A finger as what drags a tab. It first goes sideways, because a finger that starts down scrolls a window that can.
class Finger:
    name = "a finger"

    # Drags on the page.
    def __init__(self, page):
        self._page = page
        self._point = None

    # The touch screen that the browser has during a drag.
    def screen(self):
        return self._page.touch_screen()

    # Puts the finger on the point and moves it sideways.
    def press(self, point):
        self._page.put_finger(point)
        self._point = point
        self.move(Point(point.left + SIDEWAYS, point.top))

    # Moves the finger to the point.
    def move(self, point):
        self._page.move_finger(self._point, point)
        self._point = point

    # Lifts the finger.
    def release(self):
        self._page.lift_finger()


# The width and the height of the page of the browser.
def window_size(page):
    return page.value("[innerWidth, innerHeight]")


# A point near the edge of what the window shows below the strip, or in the middle of it without an edge.
def drop_point(page, edge):
    width, height = window_size(page)
    top = max(bottom(page.area_of(STRIP)), 0)
    middle = Point(width / 2, (top + height) / 2)
    below_strip = top + min((height - top) * EDGE_SHARE, MOST_DEPTH) / 2
    return {"Left": Point(NEAR_EDGE, middle.top), "Right": Point(width - NEAR_EDGE, middle.top),
        "Top": Point(middle.left, below_strip), "Bottom": Point(middle.left, height - NEAR_EDGE)}.get(edge, middle)


# Scrolls the window to its top, presses the tab at the place, drags it over the bottom of the window, where the pages
# come into view, and then to the point for the edge. The strip and the pages lie elsewhere once the window has scrolled
# to the pages.
def drag_over_pages(page, hand, place, edge):
    page.value(f"{DOWN} = 0")
    width, height = window_size(page)
    hand.press(page.area_of(tab_at(place)).center)
    hand.move(Point(width / 2, height - NEAR_EDGE))
    page.area_of(DROP_AREA)
    hand.move(drop_point(page, edge))


# Drags the tab at the place to the edge, or to the middle without one, and waits until the strip tells it.
def drop(page, hand, place, edge):
    with hand.screen():
        drag_over_pages(page, hand, place, edge)
        hand.release()

    page.wait_for(f"[{NO_AREA}, {DOCKED_EDGE}]", [True, edge])


# Whether the highlighted area lies at the place among the pages that a tab at the edge gets, or in the middle without
# one and in a window that shows the page alone, as an expression. A docked page gets a third of the pages, but at least
# the least size of a part, and one at the left or at the top ends before the border.
def is_at_edge(edge, is_alone):
    place = "Middle" if edge is None or is_alone else edge
    return f"""(([area, pages]) => {{
        const probe = document.createElement('div');
        probe.style.width = 'var(--docked-border-width)';
        document.body.append(probe);
        const border = probe.getBoundingClientRect().width;
        probe.remove();
        const rem = Number.parseFloat(getComputedStyle(document.documentElement).fontSize);
        const across = Math.max(pages.width / 3, {LEAST_PAGE[0]} * rem);
        const down = Math.max(pages.height / 3, {LEAST_PAGE[1]} * rem);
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
        page.save_screenshot(f"Tab-drag-{name.replace(' ', '-')}")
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
    moved = Point(now.left - pages.left, now.top - pages.top)
    return (now.width, now.height) == (pages.width, pages.height) and max(abs(shown.left + moved.left - after.left),
        abs(shown.top + moved.top - after.top), abs(shown.width - after.width), abs(shown.height - after.height)) \
        <= TOLERANCE


# Drags the last tab by the mouse across the first one, which reorders the tabs, to each edge and to the middle, and
# checks that the tab goes back to its place on the way.
def check_mouse(page, results):
    last = FEW_TABS - 1
    page.value(NAME_ENTRIES)
    names = page.value(NAMES)
    mouse = Mouse(page)

    for edge in (*EDGES, None):
        mouse.press(page.area_of(tab_at(last)).center)
        mouse.move(halfway_down(page.area_of(tab_at(0)), BEFORE_THE_MIDDLE))
        reordered = page.waits_for(NAMES, [last, *range(last), FEW_TABS])
        mouse.move(drop_point(page, edge))
        back = page.waits_for(NAMES, names)
        mouse.release()
        results.check(f"A tab goes back to its place on the way to {edge or 'the middle'}", reordered and back,
            f"it was first over the first tab: {reordered}, and the entries are {page.value(NAMES)}")
        results.check_value(page, f"A tab dragged across the strip to {edge or 'the middle'}", DOCKED_EDGE, edge)

    for edge in (*EDGES, None):
        check_drop(page, results, mouse, last, edge, f"The mouse drags a tab to {edge or 'the middle'}")


# Checks under the name that the drag has ended without docking: no area, the tabs in their order, and no tab docked,
# also after the pointer moves on and the button comes up.
def check_nothing_docked(page, results, mouse, name, names):
    ended = page.waits_for(NO_AREA, True)
    mouse.move(drop_point(page, "Right"))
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
    drag_over_pages(page, mouse, last, "Left")
    page.press_key("Escape")
    check_nothing_docked(page, results, mouse, "Escape over the pages docks nothing", names)
    mouse.press(page.area_of(tab_at(last)).center)
    mouse.move(halfway_down(page.area_of(tab_at(0)), BEFORE_THE_MIDDLE))
    reordered = page.waits_for(NAMES, [last, *range(last), FEW_TABS])
    page.press_key("Escape")
    back = page.waits_for(NAMES, names)
    results.check("Escape over the strip puts the tab back", reordered and back,
        f"the tab was the first one: {reordered}, and the entries are {page.value(NAMES)}")
    check_nothing_docked(page, results, mouse, "Escape over the strip ends the drag", names)
    drag_over_pages(page, mouse, last, "Left")
    page.value("dispatchEvent(new Event('blur'))")
    check_nothing_docked(page, results, mouse, "A window that loses the focus docks nothing", names)
    drag_over_pages(page, mouse, last, "Left")
    mouse.move(Point(-NEAR_EDGE, drop_point(page, "Left").top))
    page.wait_for(NO_AREA, True)
    mouse.release()
    results.check_value(page, "A release outside the window docks nothing", f"[{DOCKED_EDGE}, {NAMES}]", [None, names])


# Checks that a release over a button of the page does not click it, and that the drag marks no text of the page.
def check_page_below(page, results, hand):
    page.click_element(tab_at(FEW_TABS - 1))
    page.value("getSelection().removeAllRanges()")
    button = page.area_of(page_button(PAGES[1])).center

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

    for size, hand, edge in product((STANDARD, LARGE), (mouse, Finger(page)), (*EDGES, None)):
        page.set_text_size(size)
        check_drop(page, results, hand, 0, edge,
            f"In the least window at a text size of {size} pixels {hand.name} drags a tab to {edge or 'the middle'}",
            True)

    drag_over_pages(page, mouse, 0, "Left")
    results.check_value(page, "The highlighted area in a contrast theme", IS_HIGHLIGHTED, [True, "solid", True])
    page.press_key("Escape")
    mouse.release()


# Drags a tab to both sides and to the middle in a wide window with a text size of 200 percent and a contrast theme,
# which still has room for two pages beside each other.
def check_large_text(page, results):
    page.set_text_size(LARGE)
    page.emulate_contrast_theme(True)

    for edge in ("Left", "Right", None):
        check_drop(page, results, Mouse(page), 0, edge,
            f"With large text the mouse drags a tab to {edge or 'the middle'}")


# Runs every check of this file on the page once the app runs.
def check_tab_drag(page, results):
    wait_for_start(page)
    page.emulate_focus()
    add_tabs(page, FEW_TABS)
    check_mouse(page, results)
    check_ends(page, results)
    mouse, finger = Mouse(page), Finger(page)

    for hand in (mouse, finger):
        check_page_below(page, results, hand)

    for edge in (*EDGES, None):
        check_drop(page, results, finger, 0, edge, f"A finger drags a tab to {edge or 'the middle'}")

    check_large_text(page, results)
    check_least_window(page, results)
