# The checks of drags that the user does not mean, in a real browser, for browser_subpath.py: a press on the header of a
# panel that slips or comes back to where it began moves no panel, and a finger that scrolls the window from a tab
# leaves the tabs in their order.
import time

from browser_app import DOWN, SETTLE_SECONDS, start_with_focus
from browser_drop_area import NO_AREA
from browser_edge import Edge
from browser_many_tabs import MANY_TABS
from browser_panel_parts import MAIN, open_page
from browser_panel_places import HANDLE, RESULTS, check_stands, check_unmoved, drop_panel, part
from browser_strip_layout import NAME_ENTRIES, NAMES, add_tabs, check_names, layout_of
from desktop.least_window import LEAST_SIZE
from driver.point import Point

# How far a press slips, and how far along the header a drag to the top edge goes, in CSS pixels.
SLIP = 5
ALONG_THE_HEADER = 100

# How far below the top of a tab the finger starts, how far it goes up before Chromium takes it over to scroll, which it
# does after 15 pixels, and how far it goes in all, in CSS pixels.
BELOW_THE_TOP = 4
BEFORE_THE_SCROLL = 12
SWIPE = 40


# Presses on the header of the panel with the results, moves the mouse to the points one after the other and lets go.
# Checks under the name that no area is highlighted at the last point and that the panel stays where it is.
def check_stays(page, results, name, start, points):
    before = page.area_of(part(RESULTS))
    page.press(start)

    for point in points:
        page.drag(point)

    time.sleep(SETTLE_SECONDS)
    has_no_area = page.value(NO_AREA)
    page.release(points[-1])
    time.sleep(SETTLE_SECONDS)
    results.check(f"{name}, with no area highlighted", has_no_area, f"no area was highlighted: {has_no_area}")
    check_unmoved(page, results, name, before)


# Checks that a press on the header of a panel that slips, and a drag that comes back to it, leave the panel where it
# is, and that a drag along the header still reaches the top edge.
def check_panel_slips(page, results):
    start_with_focus(page)
    open_page(page, page.click_element)
    start = page.area_of(HANDLE).center
    slipped = Point(start.left + SLIP, start.top)
    check_stays(page, results, "Panel stays after a press that slips", start, [slipped])
    check_stays(page, results, "Panel stays after a drag that comes back", start,
        [page.area_of(part(MAIN)).center, slipped])
    drop_panel(page, HANDLE, Point(start.left - ALONG_THE_HEADER, start.top))
    check_stands(page, results, "Panel dragged along its header to the top edge", None, Edge.TOP)


# Checks that a finger that swipes up from the last tab of the second row scrolls the window and leaves the tabs in
# their order, although the tab follows the finger into the first row until Chromium takes the finger over.
def check_swipe_from_tab(page, results):
    start_with_focus(page)
    page.set_size(*LEAST_SIZE)
    add_tabs(page, MANY_TABS)
    page.value(f"{DOWN} = 0")
    page.value(NAME_ENTRIES)
    layout = layout_of(page)
    place, entry = [(place, entry) for place, entry in enumerate(layout.entries) if entry.top == layout.rows[1]][-1]
    start = Point(entry.center.left, entry.top + BELOW_THE_TOP)
    near = Point(start.left, start.top - BEFORE_THE_SCROLL)

    with page.touch_screen():
        page.put_finger(start)
        page.move_finger(start, near)
        followed = page.waits_for(f"{NAMES}.indexOf({place}) < {place}", True)
        page.move_finger(near, Point(start.left, start.top - SWIPE))
        scrolled = page.waits_for(f"{DOWN} > 0", True)
        page.lift_finger()

    kept = check_names(page, list(range(MANY_TABS + 1)))
    results.check("A finger that scrolls from a tab leaves the tabs in their order", followed and scrolled and kept,
        f"tab {place} followed the finger first: {followed}, the window is {page.value(DOWN)} down, and the entries "
        f"are {page.value(NAMES)}")
