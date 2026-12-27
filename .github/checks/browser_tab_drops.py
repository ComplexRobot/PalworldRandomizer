# The drag that docks a tab at an edge of the window as several files of the browser checks make it.
from browser_app import DOWN
from browser_drop_area import DROP_AREA, NO_AREA
from browser_edge import Edge
from browser_menu import tab_at
from browser_strip_layout import STRIP, STRIP_LIST
from cases.geometry import bottom
from driver.point import Point

# Where the checks drop a tab, in their order: at each edge, and in the middle, for which None stands.
EVERY_PLACE = (*Edge, None)

# The distance from an edge at which a release docks a tab there, the most distance that belongs to an edge, in CSS
# pixels, and the share of the room below the strip that does.
NEAR_EDGE = 5
MOST_DEPTH = 96
EDGE_SHARE = 1 / 3

# The edge that the selected tab shows, or null.
DOCKED_EDGE = f"{STRIP_LIST}.querySelector('[aria-selected=\"true\"] .docked-mark')?.dataset.edge ?? null"


# The words for the edge, or for the middle without one.
def place_name(edge):
    return "the middle" if edge is None else edge


# The width and the height of the page of the browser.
def window_size(page):
    return page.value("[innerWidth, innerHeight]")


# A point near the edge of what the window shows below the strip, or in the middle of it without an edge.
def drop_point(page, edge):
    width, height = window_size(page)
    top = max(bottom(page.area_of(STRIP)), 0)
    middle = Point(width / 2, (top + height) / 2)
    below_strip = top + min((height - top) * EDGE_SHARE, MOST_DEPTH) / 2
    return {Edge.LEFT: Point(NEAR_EDGE, middle.top), Edge.RIGHT: Point(width - NEAR_EDGE, middle.top),
        Edge.TOP: Point(middle.left, below_strip), Edge.BOTTOM: Point(middle.left, height - NEAR_EDGE),
        None: middle}[edge]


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


# Drags the first tab to the edge, or to the middle without one, and waits until the strip tells it.
def drop_first_tab(page, hand, edge):
    with hand.screen():
        drag_over_pages(page, hand, 0, edge)
        hand.release()

    page.wait_for(f"[{NO_AREA}, {DOCKED_EDGE}]", [True, edge])
