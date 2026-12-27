# The checks of the moves of a panel to another place on its page in a real browser, for browser_subpath.py: by the
# mouse, by a finger and by the menu in the header with the keyboard, also in the least window at a large text size and
# in a contrast theme. The panels are empty so far, so the checks put a text box and a long text into the parts of the
# Generate page, and look after the moves whether these kept what the user did with them.
import json

from browser_app import (LEAVE_OUT_POSITION_AREA, MENU, PLUS, SHOWN_PAGE, TOLERANCE, page_button, wait_for_start)
from browser_text_size import LARGE
from cases.geometry import bottom, point_in, right
from cases.new_tab_page import PAGES
from desktop.least_window import LEAST_SIZE
from driver.point import Point
from driver.rectangle import Rectangle

# The parts of the Generate page by their names in the arrangement, and the area that holds them.
MAIN = "Main"
STATUS = "GenerationStatus"
RESULTS = "Results"
AREA = f"{SHOWN_PAGE}.querySelector('.docked-parts')"

# The panel that the checks move, the handle and the button of the menu in its header, and the highlighted area.
RESULTS_PART = f"{AREA}.querySelector('.docked-panel[data-part=\"Results\"]')"
HANDLE = f"{RESULTS_PART}.querySelector('.panel-handle')"
MOVE_BUTTON = f"{RESULTS_PART}.querySelector('[aria-label=\"Move Results\"]')"
DROP_AREA = "document.querySelector('.drop-area')"

# Puts a text box and a text that scrolls into the main part and each panel, scrolls the boxes and the parts, each to a
# place of its own, and marks some characters in each box. The box in the results gets the focus.
SCROLLED = 40
FILL_PARTS = f"""(() => {{
    const bodies = [...{AREA}.querySelectorAll('.main-part, .panel-body')];
    globalThis.browserCheckBoxes = bodies.map((body, place) => {{
        const box = document.createElement('textarea');
        const text = document.createElement('p');
        box.value = `The text of part ${{place}}\\n`.repeat(40);
        text.textContent = 'A text of the browser check. '.repeat(2000);
        body.append(box, text);
        return box;
    }});
    globalThis.browserCheckScroller = box => {{
        let part = box.parentElement;

        while (getComputedStyle(part).overflowY !== 'auto') {{
            part = part.parentElement;
        }}

        return part;
    }};
    globalThis.browserCheckBoxes.forEach((box, place) => {{
        box.setSelectionRange(place + 2, place + 9);
        box.scrollTop = {SCROLLED} + place;
        globalThis.browserCheckScroller(box).scrollTop = {SCROLLED} + place;
    }});
    {RESULTS_PART}.querySelector('textarea').focus({{ preventScroll: true }});
}})()"""

# What each part keeps: whether its text box is still in the page, its text, the marked characters, how far the box and
# the part are scrolled, and whether the box has the focus.
KEPT = """globalThis.browserCheckBoxes.map(box => [box.isConnected, box.value.length, box.selectionStart,
    box.selectionEnd, box.scrollTop, globalThis.browserCheckScroller(box).scrollTop,
    document.activeElement === box])"""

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

# How far from an edge of the page the pointer goes for that edge, in CSS pixels.
NEAR_EDGE = 8

# Whether the highlighted area has a line in the color that the system gives the selection.
HIGHLIGHTED = f"""(() => {{
    const probe = document.createElement('i');
    probe.style.color = 'Highlight';
    document.body.append(probe);
    const color = getComputedStyle(probe).color;
    probe.remove();
    const style = getComputedStyle({DROP_AREA});
    return style.borderTopStyle === 'solid' && Number.parseFloat(style.borderTopWidth) >= 2
        && style.borderTopColor === color;
}})()"""


# The element of the part of the name, or its strip.
def part(name):
    return f"{AREA}.querySelector(':scope > [data-part={json.dumps(name)}]')"


# Whether two areas are the same, as far as the browser measures them.
def is_same(first, second):
    return max(abs(first.left - second.left), abs(first.top - second.top), abs(first.width - second.width),
        abs(first.height - second.height)) <= TOLERANCE


# Whether the area lies at the side of the neighbor, along its whole length, or inside it at this side when is_inside
# is set.
def stands_at(area, neighbor, side, is_inside):
    ends = {"Left": (area.left, right(area), neighbor.left), "Right": (right(area), area.left, right(neighbor)),
        "Top": (area.top, bottom(area), neighbor.top), "Bottom": (bottom(area), area.top, bottom(neighbor))}
    outer, inner, edge = ends[side]
    first, second = ((area.top, neighbor.top), (area.height, neighbor.height)) if side in ("Left", "Right") \
        else ((area.left, neighbor.left), (area.width, neighbor.width))
    return max(abs((outer if is_inside else inner) - edge), abs(first[0] - first[1]),
        abs(second[0] - second[1])) <= TOLERANCE


# Checks under the name that the results stand at the side of the part, or at this edge of the whole area for None.
def check_stands(page, results, name, neighbor, side):
    area, other = page.area_of(RESULTS_PART), page.area_of(AREA if neighbor is None else part(neighbor))
    results.check(name, stands_at(area, other, side, neighbor is None),
        f"the results are at {area}, and {neighbor or 'the whole area'} at {other}, expected {side}")


# Presses on the handle of the results and moves the mouse to the point with the button down.
def drag_to(page, point):
    page.press(page.area_of(HANDLE).center)
    page.drag(point)


# Drags the results to the point by the mouse, and checks under the name that the highlighted area showed the place that
# they then have, which is at the side of the part, and that every part kept what it holds.
def check_mouse_drag(page, results, name, point, neighbor, side):
    before, kept = page.area_of(RESULTS_PART), page.value(KEPT)
    drag_to(page, point)
    shown = page.area_of(DROP_AREA)
    page.save_screenshot(f"Panel-drag-{side}-{neighbor or 'edge'}")
    results.check(f"{name}: the panel stays until the release", page.area_of(RESULTS_PART) == before,
        f"the results are at {page.area_of(RESULTS_PART)}, and were at {before}")
    page.release(point)
    page.wait_for(f"{DROP_AREA} === null", True)
    moved = page.area_of(RESULTS_PART)
    results.check(f"{name}: the highlighted area showed the place", is_same(shown, moved),
        f"it was at {shown}, and the results are at {moved}")
    check_stands(page, results, name, neighbor, side)
    results.check_value(page, f"{name}: the parts keep what they hold", KEPT, kept)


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
    before, kept = page.area_of(RESULTS_PART), page.value(KEPT)
    target = point_in(page.area_of(part(MAIN)), 0.5, 0.9)
    drag_to(page, target)
    page.area_of(DROP_AREA)
    page.press_key("Escape")
    page.wait_for(f"{DROP_AREA} === null", True)
    page.release(target)
    results.check("Panel stays after Escape", page.area_of(RESULTS_PART) == before,
        f"the results are at {page.area_of(RESULTS_PART)}, and were at {before}")

    for name, point in (("over the tab strip", page.area_of(PLUS).center),
        ("outside the window", Point(-NEAR_EDGE, target.top))):
        drag_to(page, target)
        page.area_of(DROP_AREA)
        page.drag(point)
        page.wait_for(f"{DROP_AREA} === null", True)
        page.release(point)
        results.check(f"Panel stays after a release {name}", page.area_of(RESULTS_PART) == before,
            f"the results are at {page.area_of(RESULTS_PART)}, and were at {before}")

    page.click_element(HANDLE)
    results.check("Panel stays after a click on its header", page.area_of(RESULTS_PART) == before,
        f"the results are at {page.area_of(RESULTS_PART)}, and were at {before}")
    results.check_value(page, "The parts keep what they hold without a move", KEPT, kept)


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
# hold but the focus, which the button has.
def check_keyboard(page, results):
    move_by_menu(page, results, FIRST_ROW)
    check_stands(page, results, FIRST_ROW, None, "Right")
    kept = page.value(KEPT)
    go_to_row(page, FIRST_ROW)
    results.check_value(page, "Rows of the menu that moves a panel", f"{ROWS}.toSorted()",
        sorted([FIRST_ROW, *OTHER_ROWS]))
    page.save_screenshot("Panel-menu")
    page.press_key("Escape")

    for text, (neighbor, side) in OTHER_ROWS.items():
        move_by_menu(page, results, text)
        check_stands(page, results, text, neighbor, side)
        move_by_menu(page, results, FIRST_ROW)

    results.check_value(page, "The parts keep what they hold after the moves by the menu", KEPT, kept)


# Drags the results with a finger to the left edge of the page, and back to the right of the main part.
def check_finger(page, results):
    whole = page.area_of(AREA)
    page.drag_by_finger(page.area_of(HANDLE).center, Point(whole.left + NEAR_EDGE, whole.center.top))
    page.wait_for(f"{DROP_AREA} === null", True)
    check_stands(page, results, "Panel dragged to the left edge by a finger", None, "Left")
    page.drag_by_finger(page.area_of(HANDLE).center, point_in(page.area_of(part(MAIN)), 0.8, 0.5))
    page.wait_for(f"{DROP_AREA} === null", True)
    check_stands(page, results, "Panel dragged beside the main part by a finger", MAIN, "Right")


# Checks in a contrast theme that the highlighted area has a line in a color of the system.
def check_contrast_theme(page, results):
    page.emulate_contrast_theme(True)
    target = point_in(page.area_of(part(MAIN)), 0.15, 0.5)
    drag_to(page, target)
    results.check_value(page, "Highlighted area in a contrast theme", HIGHLIGHTED, True)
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


# Checks in the least window with the text at 200 percent that a drag still moves the panel and that its menu fits, also
# in a web view without position-area. The style sheets hold two rules for web views with it that place this menu.
def check_least_window(page, results):
    page.set_size(*LEAST_SIZE)
    page.set_text_size(LARGE)
    page.value(f"{AREA}.scrollIntoView({{ block: 'nearest' }})")
    page.save_screenshot("Panels-in-the-least-window")
    whole = shown_area(page)
    page.drag_by_mouse(page.area_of(HANDLE).center, Point(whole.left + NEAR_EDGE, whole.center.top))
    check_stands(page, results, "Panel dragged in the least window at a large text size", None, "Left")
    check_menu_place(page, results, "Menu of a panel in the least window")
    taken = page.value(LEAVE_OUT_POSITION_AREA) + page.value(LEAVE_OUT_POSITION_AREA)
    results.check("Rules of the menu for web views with position-area", taken == 2, f"the style sheets held {taken}")
    check_menu_place(page, results, "Menu of a panel without position-area")


# The part of the area of the parts that the window shows.
def shown_area(page):
    area = page.area_of(AREA)
    top = max(area.top, 0)
    return Rectangle(area.left, top, area.width, min(bottom(area), LEAST_SIZE[1]) - top)


# Runs every check of this file on the page once the app runs.
def check_panel_moves(page, results):
    wait_for_start(page)
    page.emulate_focus()
    page.click_element(page_button(PAGES[1]))
    page.area_of(RESULTS_PART)
    page.value(FILL_PARTS)
    check_mouse(page, results)
    check_no_move(page, results)
    check_keyboard(page, results)
    check_finger(page, results)
    check_contrast_theme(page, results)
    check_least_window(page, results)
