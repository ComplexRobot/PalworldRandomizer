# The checks that the moves of a panel, the borders and the drag of a tab work together while a page is docked beside
# the one in the middle, for browser_subpath.py. The first of three tabs shows a page with panels and docks at the left,
# and the last one shows the New Tab page. Two parts of the docked page and the other page hold contents, which stay as
# the user left them after each step.
import json
from dataclasses import replace

from browser_app import PAGE_AREA, page_button
from browser_borders import DISTANCE, all_near, drag_border
from browser_docked_contents import pick
from browser_docked_tabs import DOCK_LEFT, NEXT_DRAWN, prepare, use_last_tab
from browser_kept_contents import WHEEL_PIXELS, leave_app
from browser_menu import tab_at
from browser_moved_borders import BELOW_STATUS, BORDERS, SIZES, border_after, check_sizes, drag_panel
from browser_page import SHIFT
from browser_page_borders import SIDES, check_sides, drag_drawn_border, moved
from browser_panel_moves import AREA, DROP_AREA, RESULTS, STATUS, check_stands, drag_to, part
from browser_panel_parts import MAIN, PAGE, RIGHT
from browser_tab_drag import Mouse, drag_over_pages, drop
from cases.contents_state import ContentsState
from cases.page_cases import CONTENTS, SELECTED_WORD, TYPED_WORDS
from driver.point import Point

# The size of a window in which a third has room for a panel beside the main part, also after the border between them
# moved, in CSS pixels.
WINDOW_SIZE = (3000, 900)

# The names of the contents, each with the selector of the element that holds them: the panel that moves and the main
# part of the first page, and the page of the last tab.
FIRST_PAGE_PLACES = {CONTENTS: f"[data-part='{RESULTS}'] .panel-body", "Text box in the main part": ".main-part"}
LAST_PAGE_PLACES = {"Text box in the other page": ".page"}

# The state of all contents once the user typed, selected and scrolled, whatever has the focus.
USED = ContentsState(True, TYPED_WORDS, SELECTED_WORD, 0, WHEEL_PIXELS, "")

# How far a part may stand from its place, in percent of its page. A border is as wide in each page, so the shares of
# the parts beside it change a little with the width of the page.
PERCENT_TOLERANCE = 1

# The left, the top, the width and the height of the panels and the main part in percent of the docked page, one after
# the other.
PLACES = f"""(page => {json.dumps([RESULTS, MAIN, STATUS])}
    .map(name => [...{AREA}.children].find(part => part.dataset.part === name).getBoundingClientRect())
    .flatMap(area => [(area.left - page.left) / page.width, (area.top - page.top) / page.height,
        area.width / page.width, area.height / page.height]).map(share => 100 * share))
    ({AREA}.getBoundingClientRect())"""

# The borders that show, those between the pages and those in the docked page, and where they are.
ALL_BORDERS = "[...document.querySelectorAll('.docked-border')].filter(border => border.getClientRects().length > 0)"
BORDER_PLACES = f"""{ALL_BORDERS}.map(border => border.getBoundingClientRect())
    .flatMap(({{ left, top, width, height }}) => [left, top, width, height])"""

# How far the highlighted area is from the left and the top of the pages, and how much wider it is.
FROM_TOP_EDGE = f"""(([area, pages]) => [area.left - pages.left, area.top - pages.top, area.width - pages.width])(
    [{DROP_AREA}, {PAGE_AREA}].map(element => element.getBoundingClientRect()))"""

# For each border, whether the highlighted area lies above it where both are. The area lets the pointer by, so it takes
# the pointer while the function looks for what lies on top.
UNDER_DROP_AREA = f"""(drop => {{
    const area = drop.getBoundingClientRect();
    drop.style.pointerEvents = 'auto';
    const found = {ALL_BORDERS}.map(border => {{
        const place = border.getBoundingClientRect();
        const [left, top] = [Math.max(area.left, place.left), Math.max(area.top, place.top)];
        const [right, bottom] = [Math.min(area.right, place.right), Math.min(area.bottom, place.bottom)];
        return left < right && top < bottom
            && document.elementFromPoint((left + right) / 2, (top + bottom) / 2) === drop;
    }});
    drop.style.pointerEvents = '';
    return found;
}})({DROP_AREA})"""


# Puts contents into each element of the places, and brings them into the state USED.
def fill(contents, page, places):
    for name, selector in places.items():
        contents.put(selector, name)
        box = f"document.querySelector('[aria-label={json.dumps(name)}]')"
        page.click_element(box)
        page.type_text(TYPED_WORDS)

        for _ in SELECTED_WORD:
            page.press_key("ArrowLeft", SHIFT)

        page.turn_wheel(page.area_of(box).center, WHEEL_PIXELS)
        page.wait_for(f"{box}.parentElement.scrollTop", WHEEL_PIXELS)


# Opens the page with panels in the first tab, fills both pages and docks the first tab at the left.
def dock_first_page(contents, page):
    page.click_element(tab_at(0))
    page.click_element(page_button(PAGE))
    page.area_of(part(RESULTS))
    fill(contents, page, FIRST_PAGE_PLACES)
    use_last_tab(page)
    fill(contents, page, LAST_PAGE_PLACES)
    pick(page, 0, DOCK_LEFT)
    use_last_tab(page)


# Checks that all contents are as the user left them.
def check_contents(contents, results, state):
    for name in (*FIRST_PAGE_PLACES, *LAST_PAGE_PLACES):
        found = replace(contents.read(name), focused="")
        results.check(f"{name} {state}", found == USED, f"the contents are {found}, expected {USED}")


# Checks under the name that the panels and the main part stand at the places, in percent of the docked page.
def check_places(page, results, name, places):
    found = page.value(PLACES)
    results.check(name, all(abs(now - then) <= PERCENT_TOLERANCE for now, then in zip(found, places, strict=True)),
        f"the parts are at {found}, expected {places}")


# Checks under the name that all borders are at the places.
def check_borders_stay(page, results, name, places):
    results.check(name, page.waits_for(all_near(BORDER_PLACES, places), True),
        f"the borders are at {page.value(BORDER_PLACES)}, expected {places}")


# Moves the results beside the main part in the docked page, and checks that they have a border there, which changes the
# widths of these two parts and leaves both pages as they are.
def check_moved_panel(contents, page, results):
    sides = page.value(SIDES)
    drag_panel(page, 0.15, 0.5)
    check_stands(page, results, "Panel moved in a docked page", MAIN, "Left")
    results.check_value(page, "Borders in a docked page after the move of a panel", BORDERS,
        [BELOW_STATUS, [RIGHT, "vertical"]])
    check_contents(contents, results, "after the move of a panel in a docked page")
    before = page.value(SIZES)
    page.value(NEXT_DRAWN)
    page.release(drag_border(page, border_after(RIGHT), DISTANCE))
    check_sizes(page, results, "Border of a moved panel in a docked page", before, (DISTANCE, 0, -DISTANCE, 0, 0, 0))
    check_sides(page, results, "Pages after a border in one of them moved", sides)
    check_contents(contents, results, "after a border in a docked page moved")


# Drags the results over the page of the last tab, and checks that no place shows for them and that the release leaves
# them where they were.
def check_panel_over_other_page(contents, page, results):
    places, sides = page.value(PLACES), page.value(SIDES)
    pages = page.area_of(PAGE_AREA)
    _, _, left, width = sides
    target = Point(pages.left + left + width / 2, pages.center.top)
    drag_to(page, target)
    page.value(NEXT_DRAWN)
    results.check_value(page, "No highlighted area for a panel over the other page", f"{DROP_AREA} === null", True)
    page.release(target)
    page.value(NEXT_DRAWN)
    check_stands(page, results, "Panel released over the other page", MAIN, "Left")
    check_places(page, results, "Parts after a panel was released over the other page", places)
    check_sides(page, results, "Pages after a panel was released over one of them", sides)
    check_contents(contents, results, "after a panel was released over the other page")


# Drags the border between the pages, and checks that both follow and that the parts of the docked page keep their
# places in it.
def check_page_border(contents, page, results):
    places, sides = page.value(PLACES), page.value(SIDES)
    page.release(drag_drawn_border(page, DISTANCE))
    check_sides(page, results, "Pages with panels after a drag of their border", moved(sides, DISTANCE))
    check_places(page, results, "Parts after a drag of the border between the pages", places)
    check_stands(page, results, "Moved panel after a drag of the border between the pages", MAIN, "Left")
    check_contents(contents, results, "after a drag of the border between the pages")


# Drags the docked tab to the top edge, where the highlighted area crosses the border between the pages and both in the
# docked page, and ends the drag with Escape. Then drags the tab to the right edge and lets go there.
def check_tab_drag(contents, page, results):
    mouse = Mouse(page)
    borders, places = page.value(BORDER_PLACES), page.value(PLACES)
    drag_over_pages(page, mouse, 0, "Top")
    results.check("Highlighted area at the top edge", page.waits_for(all_near(FROM_TOP_EDGE, [0, 0, 0]), True),
        f"it differs from the edge by {page.value(FROM_TOP_EDGE)}")
    page.save_screenshot("Docking-together-tab-drag")
    results.check_value(page, "Highlighted area above all borders", UNDER_DROP_AREA, [True] * 3)
    check_borders_stay(page, results, "Borders during the drag of a tab", borders)
    check_contents(contents, results, "during the drag of a tab")
    page.press_key("Escape")
    mouse.release()
    page.wait_for(f"{DROP_AREA} === null", True)
    check_borders_stay(page, results, "Borders after Escape in the drag of a tab", borders)
    drop(page, mouse, 0, "Right")
    check_places(page, results, "Parts of a page that a drag docked at another edge", places)
    check_contents(contents, results, "after a drag docked the tab at another edge")


# Runs every check of this file on the page once the app runs.
def check_docking_together(contents, page, results):
    try:
        prepare(page)
        page.set_size(*WINDOW_SIZE)
        dock_first_page(contents, page)
        check_contents(contents, results, "after the tab docked")
        check_moved_panel(contents, page, results)
        check_panel_over_other_page(contents, page, results)
        check_page_border(contents, page, results)
        check_tab_drag(contents, page, results)
    finally:
        page.save_screenshot("Docking-together")
        leave_app(page)
