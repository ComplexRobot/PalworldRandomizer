# The places of the panels of a page as several files of the browser checks read and change them: where the parts stand,
# how the mouse drags a panel by its header, and the menu that moves the panel with the results.
import json

from browser_app import IS_VISIBLE, MENU, SHOWN_PAGE, TOLERANCE
from browser_drop_area import DROP_AREA, NO_AREA
from browser_edge import Edge
from browser_menu import is_back_on
from browser_panel_parts import ABOVE, RIGHT, move_button, room_of
from cases.docking_keys_cases import RIGHT_EDGE
from cases.geometry import bottom, right

# The names in the arrangement of the panel that the checks move and of the other one, and the area of all parts.
RESULTS = "Results"
STATUS = "GenerationStatus"
AREA = f"{SHOWN_PAGE}.querySelector('.docked-parts')"

# The button of the menu in the header of the panel that the checks move, this panel, whether it is open, and its
# handle.
MOVE_BUTTON = move_button(RIGHT)
PANEL = f"{MOVE_BUTTON}.closest('.docked-panel')"
IS_OPEN = f"{IS_VISIBLE}({PANEL})"
HANDLE = f"{PANEL}.querySelector('.panel-handle')"

# The rows of the open menu, their texts, and the text of the row with the focus, or null.
MENU_ROWS = f"[...{MENU}?.querySelectorAll('[role=\"menuitemradio\"]') ?? []]"
ROWS = f"{MENU_ROWS}.map(row => row.lastChild.textContent)"
FOCUSED_ROW = f"{MENU}?.contains(document.activeElement) ? document.activeElement.lastChild.textContent : null"

# The rows of the menu that several files pick. The first one is that of the place at which the results stand first.
FIRST_ROW = RIGHT_EDGE
TOP_EDGE = "Top edge"
BOTTOM_EDGE = "Bottom edge"
LEFT_OF_MAIN = "Left of the main part"
RIGHT_OF_STATUS = f"Right of {ABOVE}"

# Where the mouse lets go of a panel in a part for its left and for its right side, as fractions of the width and the
# height of the part.
LEFT_SIDE = (0.15, 0.5)
RIGHT_SIDE = (0.85, 0.5)

# How far from an edge of the page the pointer goes for that edge, in CSS pixels.
NEAR_EDGE = 8


# The element of the part of the name, or its strip.
def part(name):
    return f"{AREA}.querySelector(':scope > [data-part={json.dumps(name)}]')"


# The list of the areas of the parts of the names, in the order of the names.
def areas_of(*names):
    return f"[{', '.join(part(name) for name in names)}].map(part => part.getBoundingClientRect())"


# The left, the top, the width and the height of the parts of the names in percent of the area of all parts, one after
# the other.
def shares_of(*names):
    return f"""(whole => {areas_of(*names)}
        .flatMap(area => [(area.left - whole.left) / whole.width, (area.top - whole.top) / whole.height,
            area.width / whole.width, area.height / whole.height]).map(share => 100 * share))
        ({AREA}.getBoundingClientRect())"""


# The row of the open menu with the text, or undefined.
def row_with(text):
    return f"{MENU_ROWS}.find(row => row.lastChild.textContent === {json.dumps(text)})"


# Whether two areas are the same, as far as the browser measures them.
def is_same(first, second):
    return max(abs(first.left - second.left), abs(first.top - second.top), abs(first.width - second.width),
        abs(first.height - second.height)) <= TOLERANCE


# Whether the area lies at the side of the neighbor, along its whole length and with the gap between them, or inside it
# at this side when the gap is None.
def stands_at(area, neighbor, side, gap):
    ends = {Edge.LEFT: (area.left, right(area), neighbor.left), Edge.RIGHT: (right(area), area.left, right(neighbor)),
        Edge.TOP: (area.top, bottom(area), neighbor.top), Edge.BOTTOM: (bottom(area), area.top, bottom(neighbor))}
    outer, inner, edge = ends[side]
    first, second = ((area.top, neighbor.top), (area.height, neighbor.height)) if side in (Edge.LEFT, Edge.RIGHT) \
        else ((area.left, neighbor.left), (area.width, neighbor.width))
    distance = abs(outer - edge) if gap is None else abs(abs(inner - edge) - gap)
    return max(distance, abs(first[0] - first[1]), abs(second[0] - second[1])) <= TOLERANCE


# Checks under the name that the results or their strip stand at the side of the part, or at this edge of the
# whole area for None. Between open neighbors lies a border, and beside a strip none.
def check_stands(page, results, name, neighbor, side):
    area, other = page.area_of(part(RESULTS)), page.area_of(AREA if neighbor is None else part(neighbor))
    border = room_of(page).border if page.value(IS_OPEN) else 0
    results.check(name, stands_at(area, other, side, None if neighbor is None else border),
        f"the results are at {area}, and {neighbor or 'the whole area'} at {other}, expected {side}")


# Checks under the name that the results are still where they were before.
def check_unmoved(page, results, name, before):
    now = page.area_of(part(RESULTS))
    results.check(name, now == before, f"the results are at {now}, and were at {before}")


# Presses on the handle of a panel and moves the mouse to the point with the button down.
def drag_to(page, handle, point):
    page.press(page.area_of(handle).center)
    page.drag(point)


# Drags a panel by its handle to the point, where an area has to be highlighted, and lets go there.
def drop_panel(page, handle, point):
    drag_to(page, handle, point)
    page.area_of(DROP_AREA)
    page.release(point)
    page.wait_for(NO_AREA, True)


# Opens the menu of the results with the keyboard, and goes to the row of the text with the key Down.
def go_to_row(page, text):
    page.value(f"{MOVE_BUTTON}.focus({{ focusVisible: true }})")
    page.press_key("Enter")
    page.wait_for(f"({FOCUSED_ROW}) !== null && {ROWS}.includes({json.dumps(text)})", True)
    rows = page.value(ROWS)

    for _ in range((rows.index(text) - rows.index(page.value(FOCUSED_ROW))) % len(rows)):
        page.press_key("ArrowDown")

    page.wait_for(FOCUSED_ROW, text)


# Moves the results to the place of the row with the keyboard, and checks that the button has the focus then.
def move_by_menu(page, results, text):
    go_to_row(page, text)
    page.press_key("Enter")
    results.check_value(page, f"Focus on the button after {text}", is_back_on(MOVE_BUTTON), True)
