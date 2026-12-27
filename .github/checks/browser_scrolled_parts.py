# The checks that the parts of a page with panels come back to their scroll positions, for browser_subpath.py, on a page
# with one tab. The parts are scrolled to their end, and then grow and shrink back.
from browser_app import check_near, start_with_focus
from browser_border_parts import LOW_BORDER
from browser_page import NEXT_DRAWN
from browser_panel_parts import (ABOVE, ABOVE_PLACE, MAIN_PLACE, PARTS, hide_button, open_by_strip, open_page,
    part_at)

# How many times a key moves a border.
KEY_PRESSES = 3

# Turns off the help by which Chrome brings a part back to its place itself, as it does not for all content.
TURN_OFF_ANCHORS = f"{PARTS}.forEach(part => {{ part.style.overflowAnchor = 'none'; }})"

# Scrolls each part of the page to its end, and tells how far down each part is.
SCROLL_TO_END = f"{PARTS}.forEach(part => {{ part.scrollTop = part.scrollHeight; }})"
DOWNS = f"{PARTS}.map(part => part.scrollTop)"


# Presses the key KEY_PRESSES times.
def press_repeatedly(page, key):
    for _ in range(KEY_PRESSES):
        page.press_key(key)


# Scrolls each part of a page to its end. Checks that all are there again after the panel above the main part hid, which
# made the main part larger, and opened. Checks the same of this panel after its border moved down and back.
def check_scrolled_parts(page, results):
    start_with_focus(page)
    open_page(page, page.click_element)
    page.value(TURN_OFF_ANCHORS)
    page.value(SCROLL_TO_END)
    page.value(NEXT_DRAWN)
    downs = page.value(DOWNS)
    page.click_element(hide_button(ABOVE))
    page.wait_for(f"{part_at(MAIN_PLACE)}.scrollTop < {downs[MAIN_PLACE]}", True)
    page.value(NEXT_DRAWN)
    open_by_strip(page, ABOVE)
    results.check_value(page, "Parts at their end after a panel hid and opened", DOWNS, downs)
    above, end = f"{part_at(ABOVE_PLACE)}.scrollTop", downs[ABOVE_PLACE]
    page.value(f"{LOW_BORDER}.focus()")
    press_repeatedly(page, "ArrowDown")
    page.wait_for(f"{above} < {end}", True)
    page.value(NEXT_DRAWN)
    press_repeatedly(page, "ArrowUp")
    check_near(page, results, "Panel at its end after its border moved down and back", f"[{above}]", [end])
    page.save_screenshot("Scrolled-parts")
