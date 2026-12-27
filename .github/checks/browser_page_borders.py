# The checks of the borders between the pages of docked tabs in a real browser, for browser_subpath.py, on a page with
# three tabs. The first one shows the Settings page and docks at the left, and the last one stays in use in the middle.
# The mouse, a finger and the keyboard move the border between the two, also at a text size of 200 percent, and the
# checks read the places of both pages. They look at the border in a contrast theme, and at a small window, which shows
# the page in use alone and no border. Other tabs dock, close and come back meanwhile.
from browser_app import PAGE_AREA, PLUS, TOLERANCE, page_button
from browser_borders import DISTANCE, KEY_STEP, LEAST_TARGET, PAGE_SIZE, WHOLE_LINE, all_near, drag_border
from browser_docked_contents import CLOSE_TAB, pick
from browser_docked_tabs import (DOCK_BOTTOM, DOCK_LEFT, NEXT_DRAWN, PAGE_BORDERS, PAGE_OF, TABS, UNDOCK, check_looks,
    prepare, use_last_tab)
from browser_menu import tab_at
from browser_panel_parts import LEAST_HEIGHT, LEAST_WIDTH
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from cases.geometry import bottom
from cases.new_tab_page import NEW_TAB, SETTINGS_PAGE
from desktop.least_window import LEAST_SIZE
from driver.point import Point

# The row of the menu that docks a tab at the right edge.
DOCK_RIGHT = "Dock right"

# The width of a window that has room for two pages of the least width and little more, in CSS pixels.
NARROW_WIDTH = 2 * LEAST_WIDTH * STANDARD + 100

# The first border between the pages, and how many the page area shows.
BORDER = f"{PAGE_BORDERS}[0]"
BORDER_COUNT = f"{PAGE_BORDERS}.length"

# The button that brings back the tab that closed.
UNDO = "document.querySelector('.tab-strip .undo')"

# What a screen reader needs of each border beside its role: its name, its direction, its position and the ends of that.
TOLD = f"""{PAGE_BORDERS}.map(border => [border.ariaLabel, border.ariaOrientation, border.ariaValueNow,
    border.ariaValueMin, border.ariaValueMax])"""

# The roles by which Chromium lists a separator that takes the focus.
SEPARATOR_ROLES = ("separator", "splitter")

# The color of the line in the border, its length as a share of the border, and whether it has the color of the window
# behind it.
LINE_LOOKS = f"""(border => {{
    const line = getComputedStyle(border, '::before');
    return [line.backgroundColor, Number.parseFloat(line.height) / border.getBoundingClientRect().height,
        line.backgroundColor === getComputedStyle(document.querySelector('.window')).backgroundColor];
}})({BORDER})"""

# How many pages that show lie under a border, which would cover their scroll bars or the mark of the page in use.
COVERED_PAGES = f"""(borders => [...document.querySelectorAll('.page-place')].map(page => page.getBoundingClientRect())
    .filter(page => page.width > 0 && borders.some(border => page.left < border.right - {TOLERANCE} / 2
        && border.left < page.right - {TOLERANCE} / 2 && page.top < border.bottom - {TOLERANCE} / 2
        && border.top < page.bottom - {TOLERANCE} / 2)).length)
    ({PAGE_BORDERS}.map(border => border.getBoundingClientRect()))"""

# Whether the last tab is the selected one, whose page alone has the mark of the page in use.
LAST_IN_USE = f"""{tab_at(TABS - 1)}.ariaSelected === 'true'
    && [...document.querySelectorAll('.page-place[data-in-use="true"]')].map(page => page.firstElementChild)
        .every(page => page === {PAGE_OF}({tab_at(TABS - 1)}))"""


# The left and the width, or for a border in a column the top and the height, of the pages of the tabs at the places,
# one after the other. They are measured from the page area.
def sides_of(*places, start="left", length="width"):
    tabs = ", ".join(tab_at(place) for place in places)
    return f"""(area => [{tabs}].map(tab => {PAGE_OF}(tab).parentElement.getBoundingClientRect())
        .flatMap(page => [page.{start} - area.{start}, page.{length}]))({PAGE_AREA}.getBoundingClientRect())"""


# The sides of the docked first page and of the last one beside it.
SIDES = sides_of(0, TABS - 1)


# Checks under the name that the sides, by default SIDES, get the values.
def check_sides(page, results, name, values, sides=SIDES):
    reached = page.waits_for(all_near(sides, values), True)
    results.check(name, reached, f"the pages are at {page.value(sides)}, expected {list(values)}")


# Presses the mouse on the first border between the pages and moves it by the distances, with the button still down.
# Returns where it is then. Chromium has drawn the border before, because a tab that docked or a window of another size
# may just have moved it.
def drag_drawn_border(page, across, down=0):
    page.value(NEXT_DRAWN)
    return drag_border(page, BORDER, across, down)


# The sides after the border between the two pages moved by the distance.
def moved(sides, distance):
    left, width, next_left, next_width = sides
    return [left, width + distance, next_left + distance, next_width - distance]


# Checks what a screen reader gets of the border, and that the border reaches from the top of the page area to its
# bottom.
def check_told(page, results):
    results.check_value(page, "What a border between pages tells", TOLD,
        [[SETTINGS_PAGE, "vertical", "33", "0", "100"]])
    nodes = page.send("Accessibility.getFullAXTree")["nodes"]
    names = [node.get("name", {}).get("value") for node in nodes
        if node.get("role", {}).get("value") in SEPARATOR_ROLES]
    results.check("A screen reader finds the border between pages", SETTINGS_PAGE in names, f"it finds {names}")
    area = page.area_of(PAGE_AREA)
    border = page.area_of(BORDER)
    results.check("Border over the whole height of the pages", abs(border.top - area.top) <= TOLERANCE
        and abs(bottom(border) - bottom(area)) <= TOLERANCE, f"the border is at {border}, the pages at {area}")


# Checks that both pages follow the mouse while the button is down, that the border stays after the release, that Escape
# brings the former sizes back, and that the last page stays in use with its mark in sight.
def check_mouse(page, results):
    sides = page.value(SIDES)
    end = drag_drawn_border(page, DISTANCE)
    check_sides(page, results, "Pages during a drag of their border", moved(sides, DISTANCE))
    results.check_value(page, "Page in use during a drag", LAST_IN_USE, True)
    check_looks(page, results, "during a drag of a border")
    page.release(end)
    page.hover(Point(end.left + DISTANCE, end.top))
    check_sides(page, results, "Pages after the release", moved(sides, DISTANCE))
    results.check_value(page, "Pages that a border covers", COVERED_PAGES, 0)
    results.check_value(page, "Page in use after a drag", LAST_IN_USE, True)

    end = drag_drawn_border(page, -DISTANCE)
    check_sides(page, results, "Pages dragged back", sides)
    page.press_key("Escape")
    check_sides(page, results, "Pages after Escape", moved(sides, DISTANCE))
    beyond = Point(end.left - DISTANCE, end.top)
    page.drag(beyond)
    page.release(beyond)
    check_sides(page, results, "Pages after a release that follows Escape", moved(sides, DISTANCE))


# Checks that a finger has room to hit the border and moves it.
def check_finger(page, results):
    sides = page.value(SIDES)

    with page.touch_screen():
        results.check_value(page, "Border between pages as wide as a finger needs",
            f"{BORDER}.getBoundingClientRect().width >= {LEAST_TARGET}", True)
        page.value(NEXT_DRAWN)
        start = page.area_of(BORDER).center
        page.drag_by_finger(start, Point(start.left + DISTANCE, start.top))

    page.wait_for(f"{BORDER}.getBoundingClientRect().width < {LEAST_TARGET}", True)
    check_sides(page, results, "Pages after a finger dragged their border", moved(sides, DISTANCE))
    results.check_value(page, "Page in use after a finger dragged a border", LAST_IN_USE, True)


# Checks that the arrow keys move the border with the focus.
def check_keys(page, results):
    page.value(f"{BORDER}.focus()")
    sides = page.value(SIDES)
    page.press_key("ArrowLeft")
    page.press_key("ArrowLeft")
    check_sides(page, results, "Pages after two arrow keys", moved(sides, -2 * KEY_STEP))
    page.press_key("ArrowRight")
    check_sides(page, results, "Pages after an arrow key back", moved(sides, -KEY_STEP))
    results.check_value(page, "Page in use after the keys moved a border", LAST_IN_USE, True)


# Checks that a contrast theme shows the border at rest, and with the focus in another color and at its whole length.
def check_contrast_theme(page, results):
    page.hover(page.area_of(PLUS).center)
    page.emulate_contrast_theme(True)
    page.value(f"{BORDER}.blur()")
    color, length, is_hidden = page.value(LINE_LOOKS)
    results.check("Border between pages in a contrast theme", not is_hidden and 0 < length < WHOLE_LINE,
        f"the line is {color}, covers {length} of the border and has the color of the background: {is_hidden}")
    page.value(f"{BORDER}.focus()")
    page.press_key("ArrowRight")
    focused_color, length, is_hidden = page.value(LINE_LOOKS)
    page.save_screenshot("Page-border-in-contrast-theme")
    results.check("Border between pages with the focus in a contrast theme",
        not is_hidden and focused_color != color and length > WHOLE_LINE,
        f"the line is {focused_color}, covers {length} of the border and has the color of the background: {is_hidden}")
    check_looks(page, results, "beside a border in a contrast theme")
    page.emulate_contrast_theme(False)


# Checks that the pages keep their sizes while another tab is selected, and their shares in a window of another size.
def check_kept_sizes(page, results):
    sides = page.value(SIDES)
    page.click_element(tab_at(1))
    check_sides(page, results, "Pages beside each other after another tab is selected", sides, sides_of(0, 1))
    use_last_tab(page)
    check_sides(page, results, "Pages after their tab is selected again", sides)
    room = page.area_of(PAGE_AREA).width
    border = page.area_of(BORDER).width
    page.set_size(PAGE_SIZE[0] - 2 * DISTANCE, PAGE_SIZE[1])
    share = (sides[1] + border) / room
    narrow = room - 2 * DISTANCE
    check_sides(page, results, "Shares of the pages in a narrower window",
        [0, share * narrow - border, share * narrow, (1 - share) * narrow])
    page.set_size(*PAGE_SIZE)
    check_sides(page, results, "Pages in a window that is as wide as before", sides)


# Docks the middle one of the tabs at the right edge, closes the first one and moves the border that is left. Checks
# that the first page then comes back to its place and its size, and brings the middle tab back.
def check_closed_tab(page, results):
    pick(page, 1, DOCK_RIGHT)
    results.check_value(page, "Borders between three pages", BORDER_COUNT, 2)
    first = sides_of(0)
    before = page.value(first)
    pick(page, 0, CLOSE_TAB)
    results.check_value(page, "Borders after a docked tab closed", BORDER_COUNT, 1)
    page.release(drag_drawn_border(page, -DISTANCE))
    page.value(NEXT_DRAWN)
    page.click_element(UNDO)
    results.check_value(page, "Borders after the tab came back", BORDER_COUNT, 2)
    check_sides(page, results, "Page that came back after another border moved", before, first)
    pick(page, 1, UNDOCK)
    use_last_tab(page)
    results.check_value(page, "Borders after a tab went back to the middle", BORDER_COUNT, 1)


# Checks at the text size that the mouse, dragged as far as it goes, leaves each page the least width. The page before
# the border gives the room for it.
def check_least_width(page, results, text_size, state):
    room = page.area_of(PAGE_AREA).width
    border = page.area_of(BORDER).width
    least = LEAST_WIDTH * text_size
    page.release(drag_drawn_border(page, PAGE_SIZE[0]))
    check_sides(page, results, f"Least width of the page after a border {state}",
        [0, room - least - border, room - least, least])
    page.release(drag_drawn_border(page, -PAGE_SIZE[0]))
    check_sides(page, results, f"Least width of the page before a border {state}",
        [0, least - border, least, room - least])
    results.check_value(page, f"Texts of pages beside a border {state}", CUT_TEXTS, [])
    page.save_screenshot(f"Page-border-{state.replace(' ', '-')}")


# Checks that no smaller window and no larger text makes a page smaller than the least width, that the border moves by
# the mouse and by the keys with the large text too, and that a window without room for both pages shows the page in use
# alone, and both in their sizes again once it grows.
def check_small_window(page, results):
    check_least_width(page, results, STANDARD, "at the standard text size")
    least = LEAST_WIDTH * STANDARD
    border = page.area_of(BORDER).width
    page.set_size(NARROW_WIDTH, PAGE_SIZE[1])
    room = page.area_of(PAGE_AREA).width
    check_sides(page, results, "Least width of a page in a narrower window", [0, least - border, least, room - least])
    page.set_size(*PAGE_SIZE)

    page.set_text_size(LARGE)
    check_least_width(page, results, LARGE, "with large text")
    sides = page.value(SIDES)
    page.release(drag_drawn_border(page, DISTANCE))
    check_sides(page, results, "Pages after a drag with large text", moved(sides, DISTANCE))
    page.value(f"{BORDER}.focus()")
    page.press_key("ArrowLeft")
    sides = moved(sides, DISTANCE - KEY_STEP * LARGE / STANDARD)
    check_sides(page, results, "Pages after an arrow key with large text", sides)

    page.set_size(*LEAST_SIZE)
    width = page.area_of(PAGE_AREA).width
    results.check_value(page, "No border in a small window", BORDER_COUNT, 0)
    check_sides(page, results, "Page in use alone in a small window", [0, width], sides_of(TABS - 1))
    page.set_size(*PAGE_SIZE)
    check_sides(page, results, "Pages in a window that grew again", sides)
    page.set_text_size(STANDARD)


# Docks the first tab at the bottom, and checks that the mouse and the keys move the border above it up and down, no
# further than the least height.
def check_column(page, results):
    pick(page, 0, DOCK_BOTTOM)
    use_last_tab(page)
    column = sides_of(TABS - 1, 0, start="top", length="height")
    results.check_value(page, "What a border in a column of pages tells", TOLD,
        [[NEW_TAB, "horizontal", "67", "0", "100"]])
    sides = page.value(column)
    page.release(drag_drawn_border(page, DISTANCE, -DISTANCE))
    check_sides(page, results, "Pages in a column after a drag", moved(sides, -DISTANCE), column)
    page.value(f"{BORDER}.focus()")
    page.press_key("ArrowDown")
    check_sides(page, results, "Pages in a column after an arrow key", moved(sides, KEY_STEP - DISTANCE), column)
    results.check_value(page, "Pages in a column that a border covers", COVERED_PAGES, 0)
    page.release(drag_drawn_border(page, 0, PAGE_SIZE[1]))
    room = page.area_of(PAGE_AREA).height
    least = LEAST_HEIGHT * STANDARD
    check_sides(page, results, "Least height of a page",
        [0, room - least - page.area_of(BORDER).height, room - least, least], column)
    page.save_screenshot("Page-border-in-a-column")


# Runs every check of this file on the page once the app runs.
def check_page_borders(page, results):
    prepare(page)
    page.set_size(*PAGE_SIZE)
    results.check_value(page, "No border without a docked tab", BORDER_COUNT, 0)
    page.click_element(tab_at(0))
    page.click_element(page_button(SETTINGS_PAGE))
    pick(page, 0, DOCK_LEFT)
    use_last_tab(page)
    check_told(page, results)
    check_mouse(page, results)
    check_finger(page, results)
    check_keys(page, results)
    check_contrast_theme(page, results)
    check_kept_sizes(page, results)
    check_closed_tab(page, results)
    check_small_window(page, results)
    check_column(page, results)
