# The checks of the borders beside a panel that the user moved, in a real browser, for browser_subpath.py. A moved panel
# has a border beside its new neighbor, and the border changes the sizes of the two. A drag of the header of the panel
# still moves the panel, which keeps the size that the border gave it, and moves no border.
import json

from browser_app import SHOWN_PAGE, TOLERANCE, check_near, start_with_focus
from browser_border_parts import DISTANCE, KEY_STEP, PAGE_SIZE, drag_border
from browser_edge import Edge
from browser_panel_parts import ABOVE, MAIN, RIGHT, open_page, room_of
from browser_panel_places import (BOTTOM_EDGE, HANDLE, LEFT_SIDE, RESULTS, RIGHT_SIDE, STATUS, areas_of, check_stands,
    drop_panel, move_by_menu, part)
from cases.geometry import point_in, right

# The name of a border after the main part, and the borders of the page by their names and their directions.
AFTER_MAIN = "the main part"
BORDERS = f"""[...{SHOWN_PAGE}.querySelectorAll('.docked-border')]
    .map(border => [border.ariaLabel, border.ariaOrientation])"""

# The border below the status, which no move of the results beside the main part changes.
BELOW_STATUS = [ABOVE, "horizontal"]

# The width and the height of the results, of the main part and of the status, one after the other.
SIZES = f"{areas_of(RESULTS, MAIN, STATUS)}.flatMap(area => [area.width, area.height])"


# The border that goes by the name.
def border_after(name):
    return f"{SHOWN_PAGE}.querySelector('.docked-border[aria-label={json.dumps(name)}]')"


# Checks under the name that the parts get the sizes, which differ from those before by the changes.
def check_sizes(page, results, name, before, changes):
    check_near(page, results, name, SIZES, [size + change for size, change in zip(before, changes, strict=True)])


# Drags the results by their header to the place in the main part, such as LEFT_SIDE.
def drag_panel(page, place):
    drop_panel(page, HANDLE, point_in(page.area_of(part(MAIN)), *place))


# Checks that the results have a border at the left of the main part, from the one to the other and as high as both,
# and that this border changes the widths of the two alone.
def check_new_border(page, results):
    drag_panel(page, LEFT_SIDE)
    check_stands(page, results, "Panel moved beside the main part", MAIN, Edge.LEFT)
    results.check_value(page, "Borders after the move of a panel", BORDERS, [BELOW_STATUS, [RIGHT, "vertical"]])
    border, panel, main = (page.area_of(element) for element in (border_after(RIGHT), part(RESULTS), part(MAIN)))
    fits = max(abs(border.left - right(panel)), abs(right(border) - main.left), abs(border.top - panel.top),
        abs(border.height - panel.height)) <= TOLERANCE
    results.check("Border between a moved panel and its neighbor", fits,
        f"the border is at {border}, the panel at {panel} and the main part at {main}")
    before = page.value(SIZES)
    page.release(drag_border(page, border_after(RIGHT), DISTANCE))
    check_sizes(page, results, "Border of a moved panel dragged", before, (DISTANCE, 0, -DISTANCE, 0, 0, 0))
    page.save_screenshot("Border-of-a-moved-panel")


# Checks that a drag of the header moves the panel to the other side of the main part. The panel keeps the width that
# the border gave it, and the border now takes its room from the main part, which comes first. The border there works.
def check_header_drag(page, results):
    before, width = page.value(SIZES), room_of(page).border
    drag_panel(page, RIGHT_SIDE)
    check_stands(page, results, "Panel with a border dragged by its header", MAIN, Edge.RIGHT)
    check_sizes(page, results, "Sizes after a drag of the header", before, (width, 0, -width, 0, 0, 0))
    results.check_value(page, "Borders after a drag of the header", BORDERS, [BELOW_STATUS, [AFTER_MAIN, "vertical"]])
    before = page.value(SIZES)
    page.release(drag_border(page, border_after(AFTER_MAIN), -DISTANCE))
    check_sizes(page, results, "Border dragged after a drag of the header", before, (DISTANCE, 0, -DISTANCE, 0, 0, 0))


# Checks that the keyboard alone moves the panel to the bottom edge and then the border above it.
def check_keyboard(page, results):
    move_by_menu(page, results, BOTTOM_EDGE)
    results.check_value(page, "Borders after a move by the menu", BORDERS, [BELOW_STATUS, [AFTER_MAIN, "horizontal"]])
    before = page.value(SIZES)
    page.value(f"{border_after(AFTER_MAIN)}.focus()")
    page.press_key("ArrowUp")
    check_sizes(page, results, "Border of a moved panel moved by a key", before, (0, KEY_STEP, 0, -KEY_STEP, 0, 0))


# Runs every check of this file on the page once the app runs.
def check_moved_borders(page, results):
    start_with_focus(page)
    page.set_size(*PAGE_SIZE)
    open_page(page, page.click_element)
    check_new_border(page, results)
    check_header_drag(page, results)
    check_keyboard(page, results)
