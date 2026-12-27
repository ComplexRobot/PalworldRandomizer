# The borders between the parts of a page and between the pages of docked tabs as several files of the browser checks
# use them: where they and the parts are, how the mouse and a finger drag one, and how one looks.
from browser_app import IS_VISIBLE, PAGE_AREA, PLUS, SHOWN_PAGE, TOLERANCE, all_near, check_near
from browser_page import NEXT_DRAWN
from browser_phone import LEAST_TARGET
from cases.geometry import bottom
from driver.point import Point

# The size of the page in CSS pixels, which holds the parts beside each other at both text sizes.
PAGE_SIZE = (1600, 900)

# How far the checks drag a border and how far an arrow key moves it at the standard text size, in CSS pixels.
DISTANCE = 100
KEY_STEP = 16

# The first border between parts beside each other and the first one between parts one below the other on the page that
# shows.
BORDER = f"{SHOWN_PAGE}.querySelector('.docked-border[aria-orientation=\"vertical\"]')"
LOW_BORDER = f"{SHOWN_PAGE}.querySelector('.docked-border[aria-orientation=\"horizontal\"]')"

# Whether the first panel of the page is open.
IS_OPEN = f"{IS_VISIBLE}({SHOWN_PAGE}.querySelector('.docked-panel'))"

# The width of the first panel and of the main part.
WIDTHS = f"""['.docked-panel', '.docked-part']
    .map(part => {SHOWN_PAGE}.querySelector(part).getBoundingClientRect().width)"""

# The borders that show, those between the pages and those between the parts of a page, and where they are.
ALL_BORDERS = "[...document.querySelectorAll('.docked-border')].filter(border => border.getClientRects().length > 0)"
BORDER_PLACES = f"""{ALL_BORDERS}.map(border => border.getBoundingClientRect())
    .flatMap(({{ left, top, width, height }}) => [left, top, width, height])"""

# The left, the top, the width and the height of each page, each part of the pages and each border, all 0 for one that
# does not show.
PLACES = f"""[...document.querySelectorAll('.page-place, [data-part], .docked-border')]
    .map(part => {IS_VISIBLE}(part) ? part.getBoundingClientRect() : new DOMRect())
    .flatMap(({{ left, top, width, height }}) => [left, top, width, height])"""

# The function that tells how many of the elements lie under one of the borders, which would cover their scroll bars.
COVERED_COUNT = f"""((elements, borders) => {{
    const [areas, lines] = [elements, borders].map(list => list.map(element => element.getBoundingClientRect()));
    return areas.filter(area => lines.some(line => area.left < line.right - {TOLERANCE} / 2
        && line.left < area.right - {TOLERANCE} / 2 && area.top < line.bottom - {TOLERANCE} / 2
        && line.top < area.bottom - {TOLERANCE} / 2)).length;
}})"""

# The function that gives the color of the line in an upright border, its length as a share of the border, and whether
# this color is that of the element, which has the color of the background in a contrast theme.
LINE_LOOKS = """((border, element) => {
    const line = getComputedStyle(border, '::before');
    return [line.backgroundColor, Number.parseFloat(line.height) / border.getBoundingClientRect().height,
        line.backgroundColor === getComputedStyle(element).backgroundColor];
})"""

# The share of the border from which its line counts as grown to the whole length.
WHOLE_LINE = 0.99


# Checks under the name that the first panel and the main part get the widths.
def check_widths(page, results, name, *widths):
    check_near(page, results, name, WIDTHS, widths)


# Presses the mouse on the border and moves it by the distances, with the button still down. Returns where it is then.
def drag_border(page, border, across, down=0):
    start = page.area_of(border).center
    end = Point(start.left + across, start.top + down)
    page.press(start)
    page.drag(end)
    return end


# Drags the border as drag_border does, once Chromium has drawn it at its place, because a panel or a page that moved or
# a window of another size may just have moved it.
def drag_drawn_border(page, border, across, down=0):
    page.value(NEXT_DRAWN)
    return drag_border(page, border, across, down)


# Drags the border, right and up, and waits until one of the borders moved.
def move_border(page, border):
    places = page.value(BORDER_PLACES)
    page.release(drag_drawn_border(page, border, DISTANCE, -DISTANCE))
    page.wait_for(all_near(BORDER_PLACES, places), False)


# Checks under the name that the border is wide enough for a finger on a touch screen, and then drags it to the right by
# a finger. check_wide checks the page while its borders are wide. Ends once the border is as narrow as before.
def check_finger_drag(page, results, name, border, check_wide=lambda: None):
    with page.touch_screen():
        results.check_value(page, name, f"{border}.getBoundingClientRect().width >= {LEAST_TARGET}", True)
        check_wide()
        page.value(NEXT_DRAWN)
        start = page.area_of(border).center
        page.drag_by_finger(start, Point(start.left + DISTANCE, start.top))

    page.wait_for(f"{border}.getBoundingClientRect().width < {LEAST_TARGET}", True)


# Checks under the name that the border reaches from the top of the page area to its bottom.
def check_whole_height(page, results, name, border):
    whole, area = page.area_of(PAGE_AREA), page.area_of(border)
    results.check(name, abs(area.top - whole.top) <= TOLERANCE and abs(bottom(area) - bottom(whole)) <= TOLERANCE,
        f"the border is at {area}, and the page area at {whole}")


# Gives the page a contrast theme, which stays on, and checks that it shows the upright border of the name at rest, and
# with the focus in another color and at its whole length. The element has the color of the background.
def check_line(page, results, name, border, element):
    looks = f"{LINE_LOOKS}({border}, {element})"
    page.hover(page.area_of(PLUS).center)
    page.emulate_contrast_theme(True)
    page.value(f"{border}.blur()")
    color, length, is_hidden = page.value(looks)
    page.save_screenshot(f"{name}-in-contrast-theme")
    results.check(f"{name} in a contrast theme", not is_hidden and 0 < length < WHOLE_LINE,
        f"the line is {color}, covers {length} of the border and has the color of the background: {is_hidden}")
    page.value(f"{border}.focus()")
    page.press_key("ArrowRight")
    focused_color, length, is_hidden = page.value(looks)
    page.save_screenshot(f"{name}-with-focus-in-contrast-theme")
    results.check(f"{name} with the focus in a contrast theme",
        not is_hidden and focused_color != color and length > WHOLE_LINE,
        f"the line is {focused_color}, covers {length} of the border and has the color of the background: {is_hidden}")
