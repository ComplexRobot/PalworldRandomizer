# The checks of the panels of a page in a real browser, for browser_subpath.py. The first case uses them by the mouse
# and by the keyboard in a wide page, and then in the least window of the desktop app with a text size of 200 percent
# and in a contrast theme. In the second case a finger alone uses them on a tablet and on a phone. The checks put a text
# box and a high space into each part, because the panels are empty so far.
from browser_app import SHOWN_PAGE, page_button, wait_for_start
from browser_contrast import contrast_of
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_page import SHIFT
from browser_panel_parts import (ABOVE, ABOVE_PLACE, ALL_KEPT, CONTENT_HEIGHT, FILL_PARTS, FOCUSED, KEPT, MAIN_PLACE,
    MARK_AND_SCROLL, PAGE, PARTS, RIGHT, RIGHT_PLACE, TYPED, box_in, check_kept, check_parts, hide_button, hide_name,
    part_at, room_of, strip_of)
from browser_phone import APP, CONTROL_FAULTS
from browser_text_size import CUT_TEXTS, LARGE, STANDARD
from desktop.least_window import LEAST_SIZE
from driver.point import Point

# The width and the height of the screen of a tablet, whose page has room for all parts, and of a phone, in CSS pixels.
TABLET = (1024, 768)
PHONE = (360, 640)

# The least contrast of a line with what lies beside it and of a text with its background, by WCAG 2.2 at the level AA.
LINE_CONTRAST = 3
TEXT_CONTRAST = 4.5

# The colors of the line, the background and the text of each strip and open panel that shows, whether the line has a
# width, and the outline of the control with the focus with its distance from the edge.
LOOKS = f"""[...{SHOWN_PAGE}.querySelectorAll('.docked-panel, .panel-strip')]
    .filter(part => part.checkVisibility({{ visibilityProperty: true }}))
    .map(part => getComputedStyle(part)).map(style => [style.borderTopColor, style.backgroundColor, style.color]
        .map(color => color.match(/[0-9.]+/g).slice(0, 3).map(Number))
        .concat(Number.parseFloat(style.borderTopWidth) > 0))"""
RING = """(style => [style.outlineStyle, Number.parseFloat(style.outlineOffset) < 0])(
    getComputedStyle(document.activeElement))"""


# Opens the page with the two panels with the way to press a button, and puts the contents into each part.
def open_page(page, press):
    press(page_button(PAGE))
    page.wait_for(f"{PARTS}.length", 3)
    page.value(FILL_PARTS)
    page.wait_for(f"{part_at(RIGHT_PLACE)}.scrollHeight > {part_at(RIGHT_PLACE)}.clientHeight", True)


# Checks that the page of a small area shows every control in reach and no cut text.
def check_reach(page, results, state):
    page.save_screenshot(f"Panels-{state.replace(' ', '-')}")
    results.check_value(page, f"Controls {state}", f"{CONTROL_FAULTS}('{APP}')", [])
    results.check_value(page, f"Texts {state}", CUT_TEXTS, [])


# Types into the box of each part, hides both panels by the mouse and opens them again.
def check_mouse(page, results):
    room = room_of(page)

    for place in (RIGHT_PLACE, MAIN_PLACE, ABOVE_PLACE):
        page.click_element(box_in(place))
        page.type_text(TYPED)

    page.value(MARK_AND_SCROLL)
    check_parts(page, results, "Panels open at first", room.all_open, f"Text {ABOVE_PLACE}")
    check_kept(page, results, "before a panel hides")
    page.save_screenshot("Panels-open")
    page.click_element(hide_button(ABOVE))
    check_parts(page, results, "Panel above hidden by a click", room.above_hidden, ABOVE)
    page.click_element(hide_button(RIGHT))
    check_parts(page, results, "Both panels hidden by a click", room.all_hidden, RIGHT)
    check_kept(page, results, "while both panels are hidden")
    page.save_screenshot("Panels-hidden")
    page.click_element(strip_of(RIGHT))
    check_parts(page, results, "Panel at the right opened by a click", room.above_hidden, f"Text {RIGHT_PLACE}")
    page.click_element(strip_of(ABOVE))
    check_parts(page, results, "Both panels opened by a click", room.all_open, f"Text {ABOVE_PLACE}")
    check_kept(page, results, "after both panels opened again")


# Goes from the text box of the panel to its button, hides the panel, goes from its strip to the main part and back and
# opens the panel, with the keyboard alone. The panels keep their contents. The main part is left out, because the Tab
# key marks its text. That key then scrolls the panel to the button at its end, and another key scrolls it back.
def check_keyboard(page, results):
    room = room_of(page)
    page.press_key("Tab", SHIFT)
    results.check_value(page, "Button of a panel reached by Shift+Tab", FOCUSED, hide_name(ABOVE))
    page.press_key("Enter")
    check_parts(page, results, "Panel hidden by Enter", room.above_hidden, ABOVE)
    page.press_key("Tab")
    results.check_value(page, "Main part reached from a strip by Tab", FOCUSED, f"Text {MAIN_PLACE}")
    page.press_key("Tab", SHIFT)
    results.check_value(page, "Strip reached by Shift+Tab", FOCUSED, ABOVE)
    page.press_key("Space")
    check_parts(page, results, "Panel opened by Space", room.all_open, f"Text {ABOVE_PLACE}")
    results.check_value(page, "Contents of the panels kept with the keyboard", f"[{KEPT}[0], {KEPT}[2]]",
        [ALL_KEPT[ABOVE_PLACE], ALL_KEPT[RIGHT_PLACE]])
    page.press_key("Tab")
    end = f"{part_at(ABOVE_PLACE)}.scrollTop + {part_at(ABOVE_PLACE)}.clientHeight >= {CONTENT_HEIGHT}"
    results.check_value(page, "End of a panel reached by Tab", f"[{end}, {FOCUSED}]", [True, f"End {ABOVE_PLACE}"])
    page.press_key("PageUp")
    results.check_value(page, "Panel scrolled by a key", end, False)
    results.check_value(page, "Panel at the right not scrolled by that key", f"{KEPT}[2]", ALL_KEPT[RIGHT_PLACE])
    page.press_key("Tab", SHIFT)
    page.wait_for(FOCUSED, f"Text {ABOVE_PLACE}")


# Clicks the element after the window has scrolled to it, because the least window shows only a part of the page.
def click_in_view(page, element):
    page.value(f"{element}.scrollIntoView({{ block: 'nearest' }})")
    page.click_element(element)


# Checks the page in the least window of the desktop app at the large text size: both panels are strips, each takes the
# place of the main part once it is opened, and a larger page shows both open again.
def check_small_page(page, results):
    show_window(page, DRAWN_BUTTONS)
    page.set_text_size(LARGE)
    page.set_size(*LEAST_SIZE)
    room = room_of(page)
    check_parts(page, results, "Panels of a small page", room.all_hidden, ABOVE)
    check_reach(page, results, "of a small page")
    before = page.value(KEPT)
    click_in_view(page, strip_of(ABOVE))
    check_parts(page, results, "Panel above over a small page", room.above_covers, f"Text {ABOVE_PLACE}")
    check_reach(page, results, "of a small page under the panel above")
    page.press_key("Tab", SHIFT)
    page.press_key("Enter")
    check_parts(page, results, "Small page after Enter on the button", room.all_hidden, ABOVE)
    click_in_view(page, strip_of(RIGHT))
    check_parts(page, results, "Panel at the right over a small page", room.right_covers, f"Text {RIGHT_PLACE}")
    check_reach(page, results, "of a small page under the panel at the right")
    click_in_view(page, hide_button(RIGHT))
    check_parts(page, results, "Small page after a click on the button", room.all_hidden, RIGHT)
    results.check_value(page, "Contents kept in a small page", KEPT, before)


# Checks in a contrast theme that each panel and strip has a line around it that stands out, that its title is readable
# and that the strip that the Tab key reaches shows a ring inside its edge. The mouse shows no ring.
def check_contrast_theme(page, results):
    page.emulate_contrast_theme(True)
    page.press_key("Tab", SHIFT)
    page.press_key("Tab")
    page.wait_for(FOCUSED, RIGHT)
    page.save_screenshot("Panels-in-contrast-theme")
    check_looks(page, results, "Strips in a contrast theme")
    style, is_inside = page.value(RING)
    results.check("Focus ring of a strip in a contrast theme", style != "none" and is_inside,
        f"the outline is {style} and lies {'inside' if is_inside else 'outside'}")
    click_in_view(page, strip_of(ABOVE))
    page.wait_for(FOCUSED, f"Text {ABOVE_PLACE}")
    check_looks(page, results, "Open panel in a contrast theme")
    page.press_key("Tab", SHIFT)
    page.press_key("Enter")
    page.wait_for(FOCUSED, ABOVE)
    page.emulate_contrast_theme(False)


# Checks under the name the lines and the texts of the strips and panels that show.
def check_looks(page, results, name):
    looks = page.value(LOOKS)
    passed = [has_line and contrast_of(line, back) >= LINE_CONTRAST and contrast_of(text, back) >= TEXT_CONTRAST
        for line, back, text, has_line in looks]
    results.check(name, len(passed) > 0 and all(passed), f"the lines, backgrounds and texts are {looks}")


# Runs every check of the first case on the page once the app runs.
def check_panels(page, results):
    wait_for_start(page)
    open_page(page, page.click_element)
    check_mouse(page, results)
    check_keyboard(page, results)
    check_small_page(page, results)
    check_contrast_theme(page, results)
    page.set_text_size(STANDARD)
    page.set_size()
    check_parts(page, results, "Panels of a page that grew again", room_of(page).all_open,
        f"Text {ABOVE_PLACE}")


# Scrolls the part at the place by a finger that moves up over a third of its height.
def check_finger_scroll(page, results, place, state):
    area = page.area_of(part_at(place))
    page.value(f"{part_at(place)}.scrollTop = 0")
    page.drag_by_finger(area.center, Point(area.center.left, area.center.top - area.height / 3))
    results.check_value(page, f"Part {place} scrolled by a finger {state}", f"{part_at(place)}.scrollTop > 0", True)


# Scrolls each part on a tablet with room for all of them, and hides and opens the panel whose text box had the focus.
# The box does not get it back, because that would bring up the on-screen keyboard.
def check_tablet(page, results):
    room = room_of(page)
    page.tap_element(box_in(ABOVE_PLACE))
    page.wait_for(FOCUSED, f"Text {ABOVE_PLACE}")

    for place in (ABOVE_PLACE, MAIN_PLACE, RIGHT_PLACE):
        check_finger_scroll(page, results, place, "on a tablet")

    page.tap_element(hide_button(ABOVE))
    check_parts(page, results, "Panel hidden by a finger", room.above_hidden, ABOVE)
    page.tap_element(strip_of(ABOVE))
    check_parts(page, results, "Panel opened by a finger", room.all_open, hide_name(ABOVE))


# Opens each panel over the main part of a phone, scrolls it and hides it again.
def check_phone_panels(page, results):
    room = room_of(page)
    check_reach(page, results, "of the panels on a phone")

    for title, place, areas in ((ABOVE, ABOVE_PLACE, room.above_covers), (RIGHT, RIGHT_PLACE, room.right_covers)):
        page.tap_element(strip_of(title))
        check_parts(page, results, f"{title} opened on a phone", areas, hide_name(title))
        check_finger_scroll(page, results, place, "on a phone")
        check_reach(page, results, f"of {title} on a phone")
        page.tap_element(hide_button(title))
        check_parts(page, results, f"{title} hidden on a phone", room.all_hidden, title)


# Runs every check of the second case, that of a finger, on the page once the app runs.
def check_panels_by_finger(page, results):
    wait_for_start(page)
    page.become_phone(*TABLET)
    open_page(page, page.tap_element)
    check_tablet(page, results)
    page.become_phone(*PHONE)
    check_phone_panels(page, results)
