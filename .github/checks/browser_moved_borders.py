# The checks of the borders beside a panel that the user moved, in a real browser, for browser_subpath.py. A moved panel
# has a border beside its new neighbor, and the border changes the sizes of the two. A drag of the header of the panel
# still moves the panel, which keeps the size that the border gave it, and moves no border.
import json

from browser_app import SHOWN_PAGE, TOLERANCE, wait_for_start
from browser_borders import DISTANCE, KEY_STEP, PAGE_SIZE, all_near, drag_border
from browser_panel_moves import AREA, DROP_AREA, RESULTS, STATUS, check_stands, drag_to, move_by_menu, part
from browser_panel_parts import ABOVE, MAIN, RIGHT, room_of
from browser_panels import open_page
from cases.geometry import point_in, right

# The name of a border after the main part, and the borders of the page by their names and their directions.
AFTER_MAIN = "the main part"
BORDERS = f"""[...{SHOWN_PAGE}.querySelectorAll('.docked-border')]
    .map(border => [border.ariaLabel, border.ariaOrientation])"""

# The border below the status, which no move of the results beside the main part changes.
BELOW_STATUS = [ABOVE, "horizontal"]

# The width and the height of the results, of the main part and of the status, one after the other.
SIZES = f"""{json.dumps([RESULTS, MAIN, STATUS])}
    .map(name => [...{AREA}.children].find(part => part.dataset.part === name).getBoundingClientRect())
    .flatMap(area => [area.width, area.height])"""


# The border that goes by the name.
def border_after(name):
    return f"{SHOWN_PAGE}.querySelector('.docked-border[aria-label={json.dumps(name)}]')"


# Checks under the name that the parts get the sizes, which differ from those before by the changes.
def check_sizes(page, results, name, before, changes):
    sizes = [size + change for size, change in zip(before, changes, strict=True)]
    reached = page.waits_for(all_near(SIZES, sizes), True)
    results.check(name, reached, f"the sizes are {page.value(SIZES)}, expected {sizes}")


# Drags the results by their header to the place in the main part, given as fractions of its width and its height.
def drag_panel(page, across, down):
    point = point_in(page.area_of(part(MAIN)), across, down)
    drag_to(page, point)
    page.release(point)
    page.wait_for(f"{DROP_AREA} === null", True)


# Checks that the results have a border at the left of the main part, from the one to the other and as high as both,
# and that this border changes the widths of the two alone.
def check_new_border(page, results):
    drag_panel(page, 0.15, 0.5)
    check_stands(page, results, "Panel moved beside the main part", MAIN, "Left")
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
    drag_panel(page, 0.85, 0.5)
    check_stands(page, results, "Panel with a border dragged by its header", MAIN, "Right")
    check_sizes(page, results, "Sizes after a drag of the header", before, (width, 0, -width, 0, 0, 0))
    results.check_value(page, "Borders after a drag of the header", BORDERS, [BELOW_STATUS, [AFTER_MAIN, "vertical"]])
    before = page.value(SIZES)
    page.release(drag_border(page, border_after(AFTER_MAIN), -DISTANCE))
    check_sizes(page, results, "Border dragged after a drag of the header", before, (DISTANCE, 0, -DISTANCE, 0, 0, 0))


# Checks that the keyboard alone moves the panel to the bottom edge and then the border above it.
def check_keyboard(page, results):
    move_by_menu(page, results, "Bottom edge")
    results.check_value(page, "Borders after a move by the menu", BORDERS, [BELOW_STATUS, [AFTER_MAIN, "horizontal"]])
    before = page.value(SIZES)
    page.value(f"{border_after(AFTER_MAIN)}.focus()")
    page.press_key("ArrowUp")
    check_sizes(page, results, "Border of a moved panel moved by a key", before, (0, KEY_STEP, 0, -KEY_STEP, 0, 0))


# Runs every check of this file on the page once the app runs.
def check_moved_borders(page, results):
    wait_for_start(page)
    page.emulate_focus()
    page.set_size(*PAGE_SIZE)
    open_page(page, page.click_element)
    check_new_border(page, results)
    check_header_drag(page, results)
    check_keyboard(page, results)
