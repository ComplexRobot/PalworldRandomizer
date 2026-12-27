# The checks of the borders between the parts of a page in a real browser, for browser_subpath.py. They run on a page
# with one tab, open the Settings page and the Generate page, move the borders with the mouse, a finger and the
# keyboard, also at a text size of 200 percent, read the sizes of the parts and look at a border in a contrast theme.
# A small page, which shows its panels as strips, has no borders.
from browser_app import DOWN, IS_VISIBLE, PAGE_AREA, PLUS, SHOWN_PAGE, check_near, page_button, wait_for_start
from browser_border_parts import (BORDER, COVERED_COUNT, DISTANCE, IS_OPEN, KEY_STEP, LOW_BORDER, PAGE_SIZE, WIDTHS,
    check_finger_drag, check_line, check_whole_height, check_widths, drag_border)
from browser_panel_parts import ABOVE, LEAST_HEIGHT, LEAST_WIDTH, PAGE, hide_button, open_by_strip
from browser_strip_layout import SETTINGS_BUTTON
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from cases.border_cases import PANEL
from cases.geometry import right
from desktop.least_window import LEAST_SIZE
from driver.point import Point

# The least width of a page that shows a panel beside its main part, each in its least width.
NARROW_WIDTH = 2 * LEAST_WIDTH * STANDARD

# How many borders the page shows.
BORDER_COUNT = f"{SHOWN_PAGE}.querySelectorAll('.docked-border').length"

# The height of the first panel.
HEIGHT = f"{SHOWN_PAGE}.querySelector('.docked-panel').getBoundingClientRect().height"

# How many parts that show lie under a border.
COVERED_PARTS = f"""{COVERED_COUNT}(
    [...{SHOWN_PAGE}.querySelectorAll('.docked-part, .docked-panel')].filter({IS_VISIBLE}),
    [...{SHOWN_PAGE}.querySelectorAll('.docked-border')])"""

# What a drag must leave alone: the text that is selected and how far the window is scrolled down.
SELECTED_AND_DOWN = f"[String(getSelection()), {DOWN}]"


# The least width that the first panel has at the text size beside its border, which takes a part of it.
def least_width(page, text_size):
    return LEAST_WIDTH * text_size - page.area_of(BORDER).width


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


# Checks that the panel with the categories has the size that the border gave it after it was hidden and opened again.
def check_hidden_panel(page, results):
    panel, main = page.value(WIDTHS)
    page.click_element(hide_button(PANEL))
    results.check_value(page, "Border beside a strip", f"{BORDER} === null", True)
    open_by_strip(page, PANEL)
    check_widths(page, results, "Panel opened again", panel, main)


# Checks that a border is wide enough for a finger, which moves it. The panel gives the room for the wider border.
def check_finger(page, results):
    panel, main = page.value(WIDTHS)
    width = page.area_of(BORDER).width

    # Checks the panel while the border is wide.
    def check_panel():
        gap = page.area_of(BORDER).width - width
        check_widths(page, results, "Panel beside a border for a finger", panel - gap, main)

    check_finger_drag(page, results, "Border as wide as a finger needs", BORDER, check_panel)
    # Without the touch screen the border is as narrow as before, and the panel gets back the pixels that it took.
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
    page.click_element(page_button(PAGE))
    height = page.value(HEIGHT)
    widths = page.value(WIDTHS)
    page.release(drag_border(page, LOW_BORDER, DISTANCE, DISTANCE))
    check_near(page, results, "Border in a column dragged by the mouse", f"[{HEIGHT}]", [height + DISTANCE])
    page.value(f"{LOW_BORDER}.focus()")
    page.press_key("ArrowUp")
    check_near(page, results, "Border in a column moved by a key", f"[{HEIGHT}]", [height + DISTANCE - KEY_STEP])
    page.release(drag_border(page, LOW_BORDER, 0, -PAGE_SIZE[1]))
    least = LEAST_HEIGHT * STANDARD - page.area_of(LOW_BORDER).height
    check_near(page, results, "Least height", f"[{HEIGHT}]", [least])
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
    open_by_strip(page, ABOVE)
    results.check_value(page, "Panel over a small page without a border", f"[{IS_OPEN}, {BORDER_COUNT}]", [True, 0])
    page.save_screenshot("Small-page-without-borders")
    page.set_size(*PAGE_SIZE)
    results.check_value(page, "Borders of a page that grew again", BORDER_COUNT, 2)
    check_widths(page, results, "Widths of a page that grew again", *widths)
    check_near(page, results, "Height of a panel in a page that grew again", f"[{HEIGHT}]", [height])


# Checks that the border reaches from the top of the page area to its bottom and lies between its sides, and its name.
def check_place(page, results):
    area, border = page.area_of(PAGE_AREA), page.area_of(BORDER)
    check_whole_height(page, results, "Border over the whole height of the page", BORDER)
    results.check("Border between the sides of the page", area.left < border.left < right(area),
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
