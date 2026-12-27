# The checks of the moves of a panel to another place on its page in a real browser, for browser_subpath.py: by the
# mouse, by a finger and by the menu in the header with the keyboard, also in a contrast theme and in the least window
# at a large text size, where the panels show as strips. The checks fill the parts as those of browser_panels.py do, and
# look after the moves whether the parts kept what the user did with them.
from functools import partial

from browser_app import IS_INSIDE, MENU, NO_MENU, PLUS, leave_out_position_area, start_with_focus
from browser_drop_area import DROP_AREA, NO_AREA, check_highlight
from browser_edge import Edge
from browser_page import NEXT_DRAWN, shown
from browser_panel_parts import (ABOVE, ABOVE_PLACE, BORDER_WIDTH, FOCUSED, KEPT, MAIN, MAIN_PLACE, RIGHT, RIGHT_PLACE,
    check_kept, check_parts, hide_button, open_page, room_of, strip_of, use_parts)
from browser_panel_places import (AREA, BOTTOM_EDGE, FIRST_ROW, HANDLE, IS_OPEN, LEFT_OF_MAIN, LEFT_SIDE, MOVE_BUTTON,
    NEAR_EDGE, RESULTS, RIGHT_OF_STATUS, RIGHT_SIDE, ROWS, STATUS, TOP_EDGE, check_stands, check_unmoved, drag_to,
    go_to_row, is_same, move_by_menu, part, row_with)
from browser_text_size import LARGE
from cases.docking_keys_cases import LEFT_EDGE
from cases.geometry import bottom, point_in
from desktop.least_window import LEAST_SIZE
from driver.point import Point
from driver.rectangle import Rectangle

# What each part keeps, and the control with the focus.
STATE = f"[{KEPT}, {FOCUSED}]"

# Whether the open menu lies inside the window, whether it needs no scroll sideways, and whether its last row lies
# inside the window once it has the focus.
MENU_IN_WINDOW = f"""(menu => [{IS_INSIDE}(menu), menu.scrollWidth <= menu.clientWidth,
    {IS_INSIDE}(document.activeElement)])({MENU})"""

# The rows of the menu but the first, each with the part beside which it puts the results, or None for an edge of the
# whole area, and the side.
OTHER_ROWS = {
    LEFT_EDGE: (None, Edge.LEFT), TOP_EDGE: (None, Edge.TOP), BOTTOM_EDGE: (None, Edge.BOTTOM),
    f"Left of {ABOVE}": (STATUS, Edge.LEFT), RIGHT_OF_STATUS: (STATUS, Edge.RIGHT),
    f"Below {ABOVE}": (STATUS, Edge.BOTTOM), LEFT_OF_MAIN: (MAIN, Edge.LEFT),
    "Right of the main part": (MAIN, Edge.RIGHT),
}

# Where the strip of the results stands beside that of the status, for a place of the open panel at a side of the
# status. Two hidden panels that share a row above the main part have low strips, one below the other.
STRIP_PLACES = {(STATUS, Edge.LEFT): (STATUS, Edge.TOP), (STATUS, Edge.RIGHT): (STATUS, Edge.BOTTOM)}

# Where the mouse holds a panel low in the main part, as fractions of its width and its height.
LOW_IN_MAIN = (0.5, 0.9)


# Drags the results to the point by the mouse, and checks under the name that the highlighted area showed the place that
# they then have, which is at the side of the part, and that every part kept what it holds.
def check_mouse_drag(page, results, name, point, neighbor, side):
    before, kept = page.area_of(part(RESULTS)), page.value(STATE)
    drag_to(page, HANDLE, point)
    highlighted = page.area_of(DROP_AREA)
    page.save_screenshot(f"Panel-drag-{side}-{neighbor or 'edge'}")
    check_unmoved(page, results, f"{name}: the panel stays until the release", before)
    page.release(point)
    page.wait_for(NO_AREA, True)
    moved = page.area_of(part(RESULTS))
    results.check(f"{name}: the highlighted area showed the place", is_same(highlighted, moved),
        f"it was at {highlighted}, and the results are at {moved}")
    check_stands(page, results, name, neighbor, side)
    results.check_value(page, f"{name}: the parts keep what they hold", STATE, kept)


# Drags the results by the mouse beside the main part, to an edge of the page and beside another panel.
def check_mouse(page, results):
    main = page.area_of(part(MAIN))
    check_mouse_drag(page, results, "Panel dragged to the left of the main part", point_in(main, *LEFT_SIDE), MAIN,
        Edge.LEFT)
    whole = page.area_of(AREA)
    check_mouse_drag(page, results, "Panel dragged to the bottom edge",
        Point(whole.center.left, bottom(whole) - NEAR_EDGE), None, Edge.BOTTOM)
    status = page.area_of(part(STATUS))
    check_mouse_drag(page, results, "Panel dragged to the right of another panel", point_in(status, *RIGHT_SIDE),
        STATUS, Edge.RIGHT)


# Checks that the results stay where they are after Escape, after a release over the tab strip and after one outside the
# window, and after a press on the header without a move, which also leaves the focus.
def check_no_move(page, results):
    before, kept = page.area_of(part(RESULTS)), page.value(STATE)
    target = point_in(page.area_of(part(MAIN)), *LOW_IN_MAIN)
    drag_to(page, HANDLE, target)
    page.area_of(DROP_AREA)
    page.press_key("Escape")
    page.wait_for(NO_AREA, True)
    page.release(target)
    check_unmoved(page, results, "Panel stays after Escape", before)

    for name, point in (("over the tab strip", page.area_of(PLUS).center),
        ("outside the window", Point(-NEAR_EDGE, target.top))):
        drag_to(page, HANDLE, target)
        page.area_of(DROP_AREA)
        page.drag(point)
        page.wait_for(NO_AREA, True)
        page.release(point)
        check_unmoved(page, results, f"Panel stays after a release {name}", before)

    page.click_element(HANDLE)
    check_unmoved(page, results, "Panel stays after a click on its header", before)
    results.check_value(page, "The parts keep what they hold without a move", STATE, kept)


# Moves the results to each place of the menu and back with the keyboard alone, and checks that the parts keep what they
# hold. The button has the focus after each move.
def check_keyboard(page, results):
    move_by_menu(page, results, FIRST_ROW)
    check_stands(page, results, FIRST_ROW, None, Edge.RIGHT)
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
    page.wait_for(NO_AREA, True)
    page.wait_for(BORDER_WIDTH, border)


# Drags the results with a finger to the left edge of the page, and back to the right of the main part.
def check_finger(page, results):
    whole = page.area_of(AREA)
    drag_by_finger(page, Point(whole.left + NEAR_EDGE, whole.center.top))
    check_stands(page, results, "Panel dragged to the left edge by a finger", None, Edge.LEFT)
    drag_by_finger(page, point_in(page.area_of(part(MAIN)), *RIGHT_SIDE))
    check_stands(page, results, "Panel dragged beside the main part by a finger", MAIN, Edge.RIGHT)


# Opens the menu of the results by a press on its button, which lies in the header that starts a drag, and picks the row
# of the text by another press. Checks that the results then stand at this side of the whole area.
def check_pressed_menu(page, results, press, state, text, side):
    press(MOVE_BUTTON)
    results.check_value(page, f"Menu of a panel opened {state}", f"{row_with(text)} !== undefined", True)
    page.value(NEXT_DRAWN)
    press(row_with(text))
    page.wait_for(NO_MENU, True)
    check_stands(page, results, f"{text} picked {state}", None, side)


# Taps the element where it is on a touch screen, whose wider borders move what lies beside them.
def tap_on_touch_screen(page, element):
    with page.touch_screen():
        page.value(NEXT_DRAWN)
        page.tap_element(element)


# Moves the results by their menu to the left edge with the mouse alone, and back to the right edge with a finger alone.
def check_menu_button(page, results):
    check_pressed_menu(page, results, page.click_element, "by a click", LEFT_EDGE, Edge.LEFT)
    check_pressed_menu(page, results, partial(tap_on_touch_screen, page), "by a tap", FIRST_ROW,
        Edge.RIGHT)


# Checks the highlighted area during a drag of the results in a contrast theme.
def check_contrast_theme(page, results):
    page.emulate_contrast_theme(True)
    target = point_in(page.area_of(part(MAIN)), *LEFT_SIDE)
    drag_to(page, HANDLE, target)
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
    page.save_screenshot(name)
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

    for text, place in {FIRST_ROW: (None, Edge.RIGHT), **OTHER_ROWS}.items():
        check_small_move(page, results, text, *STRIP_PLACES.get(place, place))

    open_strip(page)
    move_by_menu(page, results, FIRST_ROW)
    check_rows(page, results, "Rows of the menu of a panel over a small page")
    page.press_key("Escape")
    check_menu_place(page, results, "Menu of a panel in the least window")
    leave_out_position_area(page, results, "Rules of the menu for web views with position-area")
    check_menu_place(page, results, "Menu of a panel without position-area")
    check_kept(page, results, "after the moves in a small page")


# Drags the strip of the results to the left edge, which moves nothing and shows no highlighted area.
def check_strip_drag(page, results):
    shown(page, AREA)
    room, whole = room_of(page), shown_area(page)
    end = Point(whole.left + NEAR_EDGE, whole.center.top)
    page.press(Point(page.area_of(strip_of(RIGHT)).center.left, whole.center.top))
    page.drag(end)
    results.check_value(page, "No highlighted area for the drag of a strip", NO_AREA, True)
    page.release(end)
    check_parts(page, results, "Strips after the drag of a strip", room.all_hidden, RIGHT)


# Drags the open results to the left edge of a small page, and checks that their strip then stands where the highlighted
# area was and has the focus.
def check_small_drag(page, results):
    open_strip(page)
    shown(page, HANDLE)
    whole = shown_area(page)
    end = Point(whole.left + NEAR_EDGE, whole.center.top)
    drag_to(page, HANDLE, end)
    highlighted = page.area_of(DROP_AREA)
    page.save_screenshot("Panel-drag-in-the-least-window")
    page.release(end)
    page.wait_for(IS_OPEN, False)
    moved = page.area_of(part(RESULTS))
    results.check("Highlighted area showed the place of the strip", is_same(highlighted, moved),
        f"it was at {highlighted}, and the strip is at {moved}")
    check_stands(page, results, "Panel dragged in a small page", None, Edge.LEFT)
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


# Runs every check of this file on the page once the app runs.
def check_panel_moves(page, results):
    start_with_focus(page)
    open_page(page, page.click_element)
    use_parts(page, (ABOVE_PLACE, MAIN_PLACE, RIGHT_PLACE))
    check_mouse(page, results)
    check_no_move(page, results)
    check_keyboard(page, results)
    check_finger(page, results)
    check_menu_button(page, results)
    check_contrast_theme(page, results)
    check_small_page(page, results)
