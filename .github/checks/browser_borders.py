# The checks of the borders between the parts of a page in a real browser, for browser_subpath.py. They run on a page
# with one tab, open the Settings page and the Generate page, move the borders with the mouse, a finger and the
# keyboard, also at a text size of 200 percent, read the sizes of the parts and look at a border in a contrast theme.
# A small page, which shows its panels as strips, has no borders.
from browser_app import DOWN, PAGE_AREA, PLUS, SHOWN_PAGE, TOLERANCE, page_button, wait_for_start
from browser_panel_parts import LEAST_HEIGHT, LEAST_WIDTH
from browser_panels import click_in_view
from browser_phone import LEAST_TARGET
from browser_strip_layout import SETTINGS_BUTTON
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from cases.border_cases import PANEL
from cases.geometry import bottom, right
from cases.new_tab_page import PAGES
from desktop.least_window import LEAST_SIZE
from driver.point import Point

# The page with a border in a row and one in a column.
GENERATE_PAGE = PAGES[1]

# The size of the page in CSS pixels, which holds the parts beside each other at both text sizes.
PAGE_SIZE = (1600, 900)

# The least width of a page that shows a panel beside its main part, each in its least width.
NARROW_WIDTH = 2 * LEAST_WIDTH * STANDARD

# How far the checks drag a border and how far an arrow key moves it, in CSS pixels.
DISTANCE = 100
KEY_STEP = 16

# The borders of the page that shows, those between parts beside each other and those between parts one below the other,
# and the buttons that hide the first panel and open it again.
BORDER = f"{SHOWN_PAGE}.querySelector('.docked-border[aria-orientation=\"vertical\"]')"
LOW_BORDER = f"{SHOWN_PAGE}.querySelector('.docked-border[aria-orientation=\"horizontal\"]')"
HIDE_BUTTON = f"{SHOWN_PAGE}.querySelector('.panel-header [aria-label^=\"Hide\"]')"
STRIP = f"{SHOWN_PAGE}.querySelector('.panel-strip')"

# How many borders the page shows, and whether its first panel is open.
BORDER_COUNT = f"{SHOWN_PAGE}.querySelectorAll('.docked-border').length"
IS_OPEN = f"{SHOWN_PAGE}.querySelector('.docked-panel').checkVisibility({{ visibilityProperty: true }})"

# The width of the first panel and of the main part, and the height of the first panel.
WIDTHS = f"""['.docked-panel', '.docked-part']
    .map(part => {SHOWN_PAGE}.querySelector(part).getBoundingClientRect().width)"""
HEIGHT = f"{SHOWN_PAGE}.querySelector('.docked-panel').getBoundingClientRect().height"

# How many parts that show lie under a border, where it would cover their scroll bars.
COVERED_PARTS = f"""(borders => [...{SHOWN_PAGE}.querySelectorAll('.docked-part, .docked-panel')]
    .filter(part => part.checkVisibility({{ visibilityProperty: true }})).map(part => part.getBoundingClientRect())
    .filter(part => borders.some(border => part.left < border.right - {TOLERANCE} / 2
        && border.left < part.right - {TOLERANCE} / 2 && part.top < border.bottom - {TOLERANCE} / 2
        && border.top < part.bottom - {TOLERANCE} / 2)).length)
    ([...{SHOWN_PAGE}.querySelectorAll('.docked-border')].map(border => border.getBoundingClientRect()))"""

# What a drag must leave alone: the text that is selected and how far the window is scrolled down.
SELECTED_AND_DOWN = f"[String(getSelection()), {DOWN}]"

# The function that gives the color of the line in an upright border, its length as a share of the border, and whether
# this color is that of the element, which has the color of the background in a contrast theme.
LINE_LOOKS = """((border, element) => {
    const line = getComputedStyle(border, '::before');
    return [line.backgroundColor, Number.parseFloat(line.height) / border.getBoundingClientRect().height,
        line.backgroundColor === getComputedStyle(element).backgroundColor];
})"""

# The share of the border from which its line counts as grown to the whole length.
WHOLE_LINE = 0.99


# The expression that tells whether each number of the list is the one at its place in the values, within the tolerance.
def all_near(numbers, values):
    return f"({numbers}).every((number, place) => Math.abs(number - {list(values)}[place]) <= {TOLERANCE})"


# Checks under the name that the first panel and the main part get the widths.
def check_widths(page, results, name, *widths):
    reached = page.waits_for(all_near(WIDTHS, widths), True)
    results.check(name, reached, f"the panel and the main part are {page.value(WIDTHS)} wide, expected {widths}")


# The least width that the first panel has at the text size beside its border, which takes a part of it.
def least_width(page, text_size):
    return LEAST_WIDTH * text_size - page.area_of(BORDER).width


# Presses the mouse on the border and moves it by the distances, with the button still down. Returns where it is then.
def drag_border(page, border, across, down=0):
    start = page.area_of(border).center
    end = Point(start.left + across, start.top + down)
    page.press(start)
    page.drag(end)
    return end


# Checks that the mouse moves the border while the button is down, also from outside the page, that it selects and
# scrolls nothing, that the border stays after the release and that Escape brings the former sizes back.
def check_mouse(page, results):
    panel, main = page.value(WIDTHS)
    end = drag_border(page, BORDER, DISTANCE)
    check_widths(page, results, "Border dragged by the mouse", panel + DISTANCE, main - DISTANCE)
    results.check_value(page, "Nothing selected or scrolled by a drag", SELECTED_AND_DOWN, ["", 0])
    page.save_screenshot("Border-dragged")
    page.release(end)
    page.hover(Point(end.left + DISTANCE, end.top))
    check_widths(page, results, "Border after the release", panel + DISTANCE, main - DISTANCE)
    results.check_value(page, "Parts that a border covers", COVERED_PARTS, 0)

    drag_border(page, BORDER, -DISTANCE)
    check_widths(page, results, "Border dragged back", panel, main)
    page.press_key("Escape")
    check_widths(page, results, "Border after Escape", panel + DISTANCE, main - DISTANCE)
    beyond = Point(end.left + DISTANCE, end.top)
    page.drag(beyond)
    page.release(beyond)
    check_widths(page, results, "Border after a release that follows Escape", panel + DISTANCE, main - DISTANCE)

    outside = drag_border(page, BORDER, -PAGE_SIZE[0])
    least = least_width(page, STANDARD)
    check_widths(page, results, "Border dragged out of the page", least, panel + main - least)
    page.release(outside)


# Checks that the panel has the size that the border gave it after it was hidden and opened again.
def check_hidden_panel(page, results):
    panel, main = page.value(WIDTHS)
    page.click_element(HIDE_BUTTON)
    results.check_value(page, "Border beside a strip", f"{BORDER} === null", True)
    page.click_element(STRIP)
    check_widths(page, results, "Panel opened again", panel, main)


# Checks that a border is wide enough for a finger, which moves it. The panel gives the room for the wider border.
def check_finger(page, results):
    panel, main = page.value(WIDTHS)
    width = page.area_of(BORDER).width

    with page.touch_screen():
        results.check_value(page, "Border as wide as a finger needs",
            f"{BORDER}.getBoundingClientRect().width >= {LEAST_TARGET}", True)
        gap = page.area_of(BORDER).width - width
        check_widths(page, results, "Panel beside a border for a finger", panel - gap, main)
        start = page.area_of(BORDER).center
        page.drag_by_finger(start, Point(start.left + DISTANCE, start.top))

    # Without the touch screen the border is as narrow as before, and the panel gets back the pixels that it took.
    page.wait_for(f"{BORDER}.getBoundingClientRect().width < {LEAST_TARGET}", True)
    check_widths(page, results, "Border dragged by a finger", panel + DISTANCE, main - DISTANCE)


# Checks that the arrow keys move the border with the focus, whose line then is as long as the border.
def check_keys(page, results):
    page.emulate_focus()
    page.value(f"{BORDER}.focus()")
    panel, main = page.value(WIDTHS)
    page.press_key("ArrowRight")
    page.press_key("ArrowRight")
    check_widths(page, results, "Border moved by the arrow keys", panel + 2 * KEY_STEP, main - 2 * KEY_STEP)
    page.press_key("ArrowLeft")
    check_widths(page, results, "Border moved back by an arrow key", panel + KEY_STEP, main - KEY_STEP)


# Gives the page a contrast theme, which stays on, and checks that it shows the upright border of the name at rest, and
# with the focus in another color and at its whole length. The element has the color of the background.
def check_line(page, results, name, border, element):
    looks = f"{LINE_LOOKS}({border}, {element})"
    page.hover(page.area_of(PLUS).center)
    page.emulate_contrast_theme(True)
    page.value(f"{border}.blur()")
    color, length, is_hidden = page.value(looks)
    page.save_screenshot(f"{name.replace(' ', '-')}-in-contrast-theme")
    results.check(f"{name} in a contrast theme", not is_hidden and 0 < length < WHOLE_LINE,
        f"the line is {color}, covers {length} of the border and has the color of the background: {is_hidden}")
    page.value(f"{border}.focus()")
    page.press_key("ArrowRight")
    focused_color, length, is_hidden = page.value(looks)
    page.save_screenshot(f"{name.replace(' ', '-')}-with-focus-in-contrast-theme")
    results.check(f"{name} with the focus in a contrast theme",
        not is_hidden and focused_color != color and length > WHOLE_LINE,
        f"the line is {focused_color}, covers {length} of the border and has the color of the background: {is_hidden}")


# Checks the look of the border beside the panel in a contrast theme.
def check_contrast_theme(page, results):
    check_line(page, results, "Border", BORDER, f"{SHOWN_PAGE}.querySelector('.docked-panel')")
    page.emulate_contrast_theme(False)


# Checks that a panel of the least width keeps it in a narrower window, where no drag turns it into a strip, and at a
# text size of 200 percent, where a drag makes it no smaller either, and that it then cuts no text and its button still
# takes a click.
def check_least_width(page, results):
    page.release(drag_border(page, BORDER, -PAGE_SIZE[0]))
    room = sum(page.value(WIDTHS))
    least = least_width(page, STANDARD)
    page.set_size(NARROW_WIDTH, PAGE_SIZE[1])
    check_widths(page, results, "Least width in a narrower window", least, room - PAGE_SIZE[0] + NARROW_WIDTH - least)

    for distance in (DISTANCE, -DISTANCE):
        page.release(drag_border(page, BORDER, distance))
        check_widths(page, results, f"Border dragged by {distance} without room", least, NARROW_WIDTH / 2)

    page.set_size(*PAGE_SIZE)
    page.set_text_size(LARGE)
    least = least_width(page, LARGE)
    check_widths(page, results, "Least width once the text is large", least, room - least)
    page.release(drag_border(page, BORDER, DISTANCE))
    check_widths(page, results, "Border dragged at a large text size", least + DISTANCE, room - least - DISTANCE)
    page.release(drag_border(page, BORDER, -PAGE_SIZE[0]))
    check_widths(page, results, "Least width at a large text size", least, room - least)
    results.check_value(page, "Texts of a panel of the least width", CUT_TEXTS, [])
    page.save_screenshot("Border-at-a-large-text-size")
    check_hidden_panel(page, results)
    page.set_text_size(STANDARD)


# Checks on the page with two borders that the one in the column moves up and down, by the mouse and by the keys, no
# further than the least height, and leaves the widths alone.
def check_column(page, results):
    page.click_element(PLUS)
    page.click_element(page_button(GENERATE_PAGE))
    height = page.value(HEIGHT)
    widths = page.value(WIDTHS)
    page.release(drag_border(page, LOW_BORDER, DISTANCE, DISTANCE))
    results.check_value(page, "Border in a column dragged by the mouse", all_near(f"[{HEIGHT}]", [height + DISTANCE]),
        True)
    page.value(f"{LOW_BORDER}.focus()")
    page.press_key("ArrowUp")
    results.check_value(page, "Border in a column moved by a key",
        all_near(f"[{HEIGHT}]", [height + DISTANCE - KEY_STEP]), True)
    page.release(drag_border(page, LOW_BORDER, 0, -PAGE_SIZE[1]))
    least = LEAST_HEIGHT * STANDARD - page.area_of(LOW_BORDER).height
    results.check_value(page, "Least height", all_near(f"[{HEIGHT}]", [least]), True)
    check_widths(page, results, "Widths after a drag of the border in the column", *widths)
    results.check_value(page, "Parts that two borders cover", COVERED_PARTS, 0)
    page.save_screenshot("Two-borders")


# Checks that a small page has no border, neither beside its strips nor beside a panel that covers the main part, and
# that the sizes that the borders gave the parts are back once the page has grown.
def check_small_page(page, results):
    widths = page.value(WIDTHS)
    height = page.value(HEIGHT)
    page.set_size(*LEAST_SIZE)
    results.check_value(page, "Strips and borders of a small page", f"[{IS_OPEN}, {BORDER_COUNT}]", [False, 0])
    click_in_view(page, STRIP)
    results.check_value(page, "Panel over a small page without a border", f"[{IS_OPEN}, {BORDER_COUNT}]", [True, 0])
    page.save_screenshot("Small-page-without-borders")
    page.set_size(*PAGE_SIZE)
    results.check_value(page, "Borders of a page that grew again", BORDER_COUNT, 2)
    check_widths(page, results, "Widths of a page that grew again", *widths)
    results.check_value(page, "Height of a panel in a page that grew again", all_near(f"[{HEIGHT}]", [height]), True)


# Checks that the border reaches from the top of the page area to its bottom, and lies in it.
def check_place(page, results):
    area = page.area_of(PAGE_AREA)
    border = page.area_of(BORDER)
    results.check("Border over the whole height of the page", abs(border.top - area.top) <= TOLERANCE
        and abs(bottom(border) - bottom(area)) <= TOLERANCE and area.left < border.left < right(area),
        f"the border is at {border}, the page at {area}")
    results.check_value(page, "Name of the border", f"{BORDER}.ariaLabel", PANEL)


# Runs every check of this file on the page once the app runs.
def check_borders(page, results):
    wait_for_start(page)
    page.set_size(*PAGE_SIZE)
    page.click_element(SETTINGS_BUTTON)
    check_place(page, results)
    check_mouse(page, results)
    check_hidden_panel(page, results)
    check_finger(page, results)
    check_keys(page, results)
    check_contrast_theme(page, results)
    check_least_width(page, results)
    check_column(page, results)
    check_small_page(page, results)
