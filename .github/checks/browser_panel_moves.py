# The checks of the moves of a panel to another place on its page in a real browser, for browser_subpath.py: by the
# mouse, by a finger and by the menu in the header with the keyboard, also in a contrast theme and in the least window
# at a large text size, where the panels show as strips. The checks fill the parts as those of browser_panels.py do, and
# look after the moves whether the parts kept what the user did with them.
import json
from functools import partial

from browser_app import LEAVE_OUT_POSITION_AREA, MENU, PLUS, SHOWN_PAGE, TOLERANCE, wait_for_start
from browser_docked_tabs import NEXT_DRAWN
from browser_panel_parts import (ABOVE_PLACE, FOCUSED, KEPT, MAIN, MAIN_PLACE, MARK_AND_SCROLL, RIGHT,
    RIGHT_PLACE, TYPED, box_in, check_kept, check_parts, hide_button, room_of, strip_of)
from browser_panels import open_page
from browser_text_size import LARGE
from cases.geometry import bottom, point_in, right
from desktop.least_window import LEAST_SIZE
from driver.point import Point
from driver.rectangle import Rectangle

# The names in the arrangement of the panel that the checks move and of the other one, and the area of all parts.
RESULTS = "Results"
STATUS = "GenerationStatus"
AREA = f"{SHOWN_PAGE}.querySelector('.docked-parts')"

# The panel that the checks move, whether it is open, the handle and the button of the menu in its header, and the
# highlighted area.
PANEL = f"{AREA}.querySelector('.panel-header [aria-label=\"Move {RIGHT}\"]').closest('.docked-panel')"
IS_OPEN = f"{PANEL}.checkVisibility({{ visibilityProperty: true }})"
HANDLE = f"{PANEL}.querySelector('.panel-handle')"
MOVE_BUTTON = f"{PANEL}.querySelector('[aria-label=\"Move {RIGHT}\"]')"
DROP_AREA = "document.querySelector('.drop-area')"

# The width of a border, which is larger while the page has a touch screen.
BORDER_WIDTH = "getComputedStyle(document.documentElement).getPropertyValue('--docked-border-width')"

# What each part keeps, and the control with the focus.
STATE = f"[{KEPT}, {FOCUSED}]"

# The texts of the rows of the open menu, and that of the row with the focus, or null.
ROWS = f"[...{MENU}?.querySelectorAll('[role=\"menuitemradio\"]') ?? []].map(row => row.lastChild.textContent)"
FOCUSED_ROW = f"{MENU}?.contains(document.activeElement) ? document.activeElement.lastChild.textContent : null"

# Whether the open menu lies inside the window, and whether its last row does once it has the focus.
MENU_IN_WINDOW = f"""(menu => {{
    const isInside = part => {{
        const {{ left, top, right, bottom }} = part.getBoundingClientRect();
        return left >= 0 && top >= 0 && right <= innerWidth && bottom <= innerHeight;
    }};
    return [isInside(menu), menu.scrollWidth <= menu.clientWidth, isInside(document.activeElement)];
}})({MENU})"""

# The row of the place at which the results stand first, and the others with the part beside which each puts the
# results, or None for an edge of the whole area, and the side.
FIRST_ROW = "Right edge"
OTHER_ROWS = {
    "Left edge": (None, "Left"), "Top edge": (None, "Top"), "Bottom edge": (None, "Bottom"),
    "Left of Generation status": (STATUS, "Left"), "Right of Generation status": (STATUS, "Right"),
    "Below Generation status": (STATUS, "Bottom"), "Left of the main part": (MAIN, "Left"),
    "Right of the main part": (MAIN, "Right"),
}

# Where the strip of the results stands beside that of the status, for a place of the open panel at a side of the
# status. Two hidden panels that share a row above the main part have low strips, one below the other.
STRIP_PLACES = {(STATUS, "Left"): (STATUS, "Top"), (STATUS, "Right"): (STATUS, "Bottom")}

# How far from an edge of the page the pointer goes for that edge, in CSS pixels.
NEAR_EDGE = 8

# Whether the line around the highlighted area has the color that the system gives the selection, how it is drawn, and
# whether it is wide enough to see.
HIGHLIGHT_LINE = f"""(area => {{
    const probe = document.createElement('i');
    probe.style.color = 'Highlight';
    document.body.append(probe);
    const {{ color }} = getComputedStyle(probe);
    probe.remove();
    const {{ borderTopColor, borderTopStyle, borderTopWidth }} = getComputedStyle(area);
    return [borderTopColor === color, borderTopStyle, Number.parseFloat(borderTopWidth) >= 2];
}})({DROP_AREA})"""


# The element of the part of the name, or its strip.
def part(name):
    return f"{AREA}.querySelector(':scope > [data-part={json.dumps(name)}]')"


# Whether two areas are the same, as far as the browser measures them.
def is_same(first, second):
    return max(abs(first.left - second.left), abs(first.top - second.top), abs(first.width - second.width),
        abs(first.height - second.height)) <= TOLERANCE


# Whether the area lies at the side of the neighbor, along its whole length and with the gap between them, or inside it
# at this side when the gap is None.
def stands_at(area, neighbor, side, gap):
    ends = {"Left": (area.left, right(area), neighbor.left), "Right": (right(area), area.left, right(neighbor)),
        "Top": (area.top, bottom(area), neighbor.top), "Bottom": (bottom(area), area.top, bottom(neighbor))}
    outer, inner, edge = ends[side]
    first, second = ((area.top, neighbor.top), (area.height, neighbor.height)) if side in ("Left", "Right") \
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


# Presses on the handle of the results and moves the mouse to the point with the button down.
def drag_to(page, point):
    page.press(page.area_of(HANDLE).center)
    page.drag(point)


# Drags the results to the point by the mouse, and checks under the name that the highlighted area showed the place that
# they then have, which is at the side of the part, and that every part kept what it holds.
def check_mouse_drag(page, results, name, point, neighbor, side):
    before, kept = page.area_of(part(RESULTS)), page.value(STATE)
    drag_to(page, point)
    shown = page.area_of(DROP_AREA)
    page.save_screenshot(f"Panel-drag-{side}-{neighbor or 'edge'}")
    results.check(f"{name}: the panel stays until the release", page.area_of(part(RESULTS)) == before,
        f"the results are at {page.area_of(part(RESULTS))}, and were at {before}")
    page.release(point)
    page.wait_for(f"{DROP_AREA} === null", True)
    moved = page.area_of(part(RESULTS))
    results.check(f"{name}: the highlighted area showed the place", is_same(shown, moved),
        f"it was at {shown}, and the results are at {moved}")
    check_stands(page, results, name, neighbor, side)
    results.check_value(page, f"{name}: the parts keep what they hold", STATE, kept)


# Drags the results by the mouse beside the main part, to an edge of the page and beside another panel.
def check_mouse(page, results):
    main = page.area_of(part(MAIN))
    check_mouse_drag(page, results, "Panel dragged to the left of the main part", point_in(main, 0.15, 0.5), MAIN,
        "Left")
    whole = page.area_of(AREA)
    check_mouse_drag(page, results, "Panel dragged to the bottom edge",
        Point(whole.center.left, bottom(whole) - NEAR_EDGE), None, "Bottom")
    status = page.area_of(part(STATUS))
    check_mouse_drag(page, results, "Panel dragged to the right of another panel", point_in(status, 0.85, 0.5), STATUS,
        "Right")


# Checks that the results stay where they are after Escape, after a release over the tab strip and after one outside the
# window, and after a press on the header without a move, which also leaves the focus.
def check_no_move(page, results):
    before, kept = page.area_of(part(RESULTS)), page.value(STATE)
    target = point_in(page.area_of(part(MAIN)), 0.5, 0.9)
    drag_to(page, target)
    page.area_of(DROP_AREA)
    page.press_key("Escape")
    page.wait_for(f"{DROP_AREA} === null", True)
    page.release(target)
    results.check("Panel stays after Escape", page.area_of(part(RESULTS)) == before,
        f"the results are at {page.area_of(part(RESULTS))}, and were at {before}")

    for name, point in (("over the tab strip", page.area_of(PLUS).center),
        ("outside the window", Point(-NEAR_EDGE, target.top))):
        drag_to(page, target)
        page.area_of(DROP_AREA)
        page.drag(point)
        page.wait_for(f"{DROP_AREA} === null", True)
        page.release(point)
        results.check(f"Panel stays after a release {name}", page.area_of(part(RESULTS)) == before,
            f"the results are at {page.area_of(part(RESULTS))}, and were at {before}")

    page.click_element(HANDLE)
    results.check("Panel stays after a click on its header", page.area_of(part(RESULTS)) == before,
        f"the results are at {page.area_of(part(RESULTS))}, and were at {before}")
    results.check_value(page, "The parts keep what they hold without a move", STATE, kept)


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
    results.check_value(page, f"Focus on the button after {text}",
        f"{MENU} === null && document.activeElement === {MOVE_BUTTON}", True)


# Moves the results to each place of the menu and back with the keyboard alone, and checks that the parts keep what they
# hold. The button has the focus after each move.
def check_keyboard(page, results):
    move_by_menu(page, results, FIRST_ROW)
    check_stands(page, results, FIRST_ROW, None, "Right")
    check_rows(page, results, "Rows of the menu that moves a panel")
    page.save_screenshot("Panel-menu")
    page.press_key("Escape")

    for text, (neighbor, side) in OTHER_ROWS.items():
        move_by_menu(page, results, text)
        check_stands(page, results, text, neighbor, side)
        move_by_menu(page, results, FIRST_ROW)

    check_kept(page, results, "after the moves by the menu")


# Opens the menu of the results at their first place, and checks under the name that it offers each place.
def check_rows(page, results, name):
    go_to_row(page, FIRST_ROW)
    results.check_value(page, name, f"{ROWS}.toSorted()", sorted([FIRST_ROW, *OTHER_ROWS]))


# Drags the results with a finger to the point, and waits until the page is without the touch screen again.
def drag_by_finger(page, point):
    border = page.value(BORDER_WIDTH)
    page.drag_by_finger(page.area_of(HANDLE).center, point)
    page.wait_for(f"{DROP_AREA} === null", True)
    page.wait_for(BORDER_WIDTH, border)


# Drags the results with a finger to the left edge of the page, and back to the right of the main part.
def check_finger(page, results):
    whole = page.area_of(AREA)
    drag_by_finger(page, Point(whole.left + NEAR_EDGE, whole.center.top))
    check_stands(page, results, "Panel dragged to the left edge by a finger", None, "Left")
    drag_by_finger(page, point_in(page.area_of(part(MAIN)), 0.8, 0.5))
    check_stands(page, results, "Panel dragged beside the main part by a finger", MAIN, "Right")


# Opens the menu of the results by a press on its button, which lies in the header that starts a drag, and picks the row
# of the text by another press. Checks that the results then stand at this side of the whole area.
def check_pressed_menu(page, results, press, state, text, side):
    press(MOVE_BUTTON)
    results.check_value(page, f"Menu of a panel opened {state}", f"{ROWS}.includes({json.dumps(text)})", True)
    page.value(NEXT_DRAWN)
    press(f"[...{MENU}?.querySelectorAll('[role=\"menuitemradio\"]') ?? []]"
        f".find(row => row.lastChild.textContent === {json.dumps(text)})")
    page.wait_for(f"{MENU} === null", True)
    check_stands(page, results, f"{text} picked {state}", None, side)


# Taps the element where it is on a touch screen, whose wider borders move what lies beside them.
def tap_on_touch_screen(page, element):
    with page.touch_screen():
        page.value(NEXT_DRAWN)
        page.tap_element(element)


# Moves the results by their menu to the left edge with the mouse alone, and back to the right edge with a finger alone.
def check_menu_button(page, results):
    check_pressed_menu(page, results, page.click_element, "by a click", "Left edge", "Left")
    check_pressed_menu(page, results, partial(tap_on_touch_screen, page), "by a tap", FIRST_ROW, "Right")


# Checks under the name that the highlighted area has a line in a color of the system, as a contrast theme needs.
def check_highlight(page, results, name):
    results.check_value(page, name, HIGHLIGHT_LINE, [True, "solid", True])


# Checks the highlighted area during a drag of the results in a contrast theme.
def check_contrast_theme(page, results):
    page.emulate_contrast_theme(True)
    target = point_in(page.area_of(part(MAIN)), 0.15, 0.5)
    drag_to(page, target)
    check_highlight(page, results, "Highlighted area in a contrast theme")
    page.save_screenshot("Panel-drag-in-contrast-theme")
    page.press_key("Escape")
    page.release(target)
    page.emulate_contrast_theme(False)


# Checks under the name that the open menu lies in the window, and that its last row does once the keyboard reaches it.
def check_menu_place(page, results, name):
    go_to_row(page, page.value(f"(button => document.getElementById(button.getAttribute('popovertarget'))"
        f".lastElementChild.lastChild.textContent)({MOVE_BUTTON})"))
    results.check_value(page, name, MENU_IN_WINDOW, [True] * 3)
    page.save_screenshot(name.replace(" ", "-"))
    page.press_key("Escape")


# Checks in the least window with the text at 200 percent, where the panels show as strips, that a drag moves no strip,
# that an open panel goes to its strip in the place that the highlighted area showed, and that the menu fits and still
# reaches each place. The parts keep what they hold.
def check_small_page(page, results):
    move_by_menu(page, results, FIRST_ROW)
    page.set_size(*LEAST_SIZE)
    page.set_text_size(LARGE)
    page.wait_for(IS_OPEN, False)
    check_strip_drag(page, results)
    check_small_drag(page, results)

    for text, place in {FIRST_ROW: (None, "Right"), **OTHER_ROWS}.items():
        check_small_move(page, results, text, *STRIP_PLACES.get(place, place))

    open_strip(page)
    move_by_menu(page, results, FIRST_ROW)
    check_rows(page, results, "Rows of the menu of a panel over a small page")
    page.press_key("Escape")
    check_menu_place(page, results, "Menu of a panel in the least window")
    taken = page.value(LEAVE_OUT_POSITION_AREA)
    results.check("Rules of the menu for web views with position-area", taken == 1, f"the style sheets held {taken}")
    check_menu_place(page, results, "Menu of a panel without position-area")
    check_kept(page, results, "after the moves in a small page")


# Drags the strip of the results to the left edge, which moves nothing and shows no highlighted area.
def check_strip_drag(page, results):
    page.value(f"{AREA}.scrollIntoView({{ block: 'nearest' }})")
    room, whole = room_of(page), shown_area(page)
    end = Point(whole.left + NEAR_EDGE, whole.center.top)
    page.press(Point(page.area_of(strip_of(RIGHT)).center.left, whole.center.top))
    page.drag(end)
    results.check_value(page, "No highlighted area for the drag of a strip", f"{DROP_AREA} === null", True)
    page.release(end)
    check_parts(page, results, "Strips after the drag of a strip", room.all_hidden, RIGHT)


# Drags the open results to the left edge of a small page, and checks that their strip then stands where the highlighted
# area was and has the focus.
def check_small_drag(page, results):
    open_strip(page)
    page.value(f"{HANDLE}.scrollIntoView({{ block: 'nearest' }})")
    whole = shown_area(page)
    end = Point(whole.left + NEAR_EDGE, whole.center.top)
    drag_to(page, end)
    shown = page.area_of(DROP_AREA)
    page.save_screenshot("Panel-drag-in-the-least-window")
    page.release(end)
    page.wait_for(IS_OPEN, False)
    moved = page.area_of(part(RESULTS))
    results.check("Highlighted area showed the place of the strip", is_same(shown, moved),
        f"it was at {shown}, and the strip is at {moved}")
    check_stands(page, results, "Panel dragged in a small page", None, "Left")
    results.check_value(page, "Focus on the strip of the dragged panel", FOCUSED, RIGHT)


# Moves the results by the menu while they cover the main part, and checks after the button hid them that their strip
# stands at the side of the part, or at this edge of the whole area for None.
def check_small_move(page, results, text, neighbor, side):
    open_strip(page)
    move_by_menu(page, results, FIRST_ROW)
    move_by_menu(page, results, text)
    results.check_value(page, f"Panel open after {text} in a small page", IS_OPEN, True)
    page.value(f"{hide_button(RIGHT)}.click()")
    page.wait_for(IS_OPEN, False)
    check_stands(page, results, f"{text} in a small page", neighbor, side)


# Opens the results over the main part of a small page with the keyboard.
def open_strip(page):
    page.value(f"{strip_of(RIGHT)}.focus({{ focusVisible: true }})")
    page.press_key("Enter")
    page.wait_for(IS_OPEN, True)


# The part of the area of the parts that the window shows.
def shown_area(page):
    area = page.area_of(AREA)
    top = max(area.top, 0)
    return Rectangle(area.left, top, area.width, min(bottom(area), LEAST_SIZE[1]) - top)


# Types into the text box of each part, marks a part of the text and scrolls the parts. The box in the results gets the
# focus last.
def use_parts(page):
    for place in (ABOVE_PLACE, MAIN_PLACE, RIGHT_PLACE):
        page.click_element(box_in(place))
        page.type_text(TYPED)

    page.value(MARK_AND_SCROLL)


# Runs every check of this file on the page once the app runs.
def check_panel_moves(page, results):
    wait_for_start(page)
    page.emulate_focus()
    open_page(page, page.click_element)
    use_parts(page)
    check_mouse(page, results)
    check_no_move(page, results)
    check_keyboard(page, results)
    check_finger(page, results)
    check_menu_button(page, results)
    check_contrast_theme(page, results)
    check_small_page(page, results)
