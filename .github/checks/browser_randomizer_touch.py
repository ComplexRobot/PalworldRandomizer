# The checks of the numbers and of a switch of the Randomizer Settings page under a finger and a pen, in a real browser,
# for browser_subpath.py. They run on a phone. A finger and a pen change a number by a sideways drag, a finger that
# moves up or down scrolls the page and changes nothing, and a tap lets the user type. A tap of a finger on a switch or
# on its name turns it. A number that the user typed without leaving its box counts before the drag of another one, by a
# finger and, on the page before it becomes that of a phone, by the mouse. Each check reads the value of the control and
# the one that the browser keeps for the next start.
import json
import time

from browser_app import IS_VISIBLE, SETTLE_SECONDS, is_focused, wait_for_start
from browser_finger import Finger
from browser_mouse import Mouse
from browser_page import shown
from browser_pages import check_text_size
from browser_panel_parts import strip_of
from browser_pen import Pen
from browser_randomizer_parts import (ADDITIONAL, COUNTS, DRAG, DRAG_STEPS, GROUP_MAXIMUM, GROUP_MINIMUM,
    GROUP_RANGE, PROBABILITY, SAVED, SPAWN_GROUPS, WEIGHTS, control_of, middle_of, open_category, open_randomizer,
    saved_value, shown_range, value_of)
from browser_text_size import PHONE
from cases.border_cases import PANEL
from driver.point import Point

# The numbers that the drags change, each with its category, its name and the expression that gives the saved one. The
# first one is a number of its own and the other one of a list.
FIRST_WEIGHT = f"({saved_value('WeightCustom')})?.[1] ?? null"
NUMBERS = ((COUNTS, "Overworld", saved_value("FieldCount")), (PROBABILITY, WEIGHTS[0], FIRST_WEIGHT))

# A number in the middle of the first of the two categories, from which the page scrolls up and down.
MIDDLE_NUMBER = "Predator"

# The values of the two ends of the range at first.
FIRST_RANGE = (1, 3)

# A number typed into one end of the range and the drag of the other one right after it: the end with the entry, the
# text, the dragged end, how far the drag goes in CSS pixels, and the range after it. The first drag has 3 steps and the
# other one 7.
TYPED_DRAGS = ((GROUP_MINIMUM, "10", GROUP_MAXIMUM, 20, (10, 13)), (GROUP_MAXIMUM, "20", GROUP_MINIMUM, 36, (8, 20)))

# How far a finger goes across and down when it scrolls, and the least that the page then moves, in CSS pixels.
SLANT = 4
SWIPE = 120
LEAST_SCROLL = 60

# What the user types into a box.
TYPED = "57"

# A switch that is on at first, and whether it is on and whether the browser keeps it as on.
SWITCH = "Nocturnal Pals Are Night-Only (Overworld)"
SWITCH_STATE = f"[{value_of(SWITCH)}, {saved_value('NightOnly')}]"

# Notes the kind of the pointer of each press.
POINTER_KIND = "globalThis.browserCheckPointer"
NOTE_POINTERS = (f"document.addEventListener('pointerdown', event => {{ {POINTER_KIND} = event.pointerType; }},"
    " { capture: true })")


# Drags the number by the distance with the tool. Checks that the box shows the new number before the release and that
# the browser keeps it only after that. The name of each check begins with the given one.
def check_drag(page, results, check, number, distance, tool):
    _, name, saved = number
    kept = page.value(saved)
    before = int(page.value(value_of(name)))
    expected = before + (DRAG_STEPS if distance > 0 else -DRAG_STEPS)
    start = middle_of(page, name)
    tool.press(start)
    tool.move(Point(start.left + distance, start.top))
    results.check_value(page, f"{check} shows its number", value_of(name), str(expected))
    during = page.value(saved)
    results.check(f"{check} saves nothing before its end", during == kept,
        f"the browser keeps {during}, before the drag {kept}")
    tool.release()
    results.check_value(page, f"{check} changes the number", f"[{value_of(name)}, {saved}]", [str(expected), expected])


# Drags the number to the right and back with the tool.
def check_right_and_left(page, results, number, tool):
    _, name, _ = number

    for side, distance in (("right", DRAG), ("left", -DRAG)):
        check_drag(page, results, f"Drag of {name} to the {side} by {tool.name}", number, distance, tool)


# Drags each number to the right and back by the finger, which leaves the focus where it was.
def check_finger_drags(page, results, finger):
    for number in NUMBERS:
        category, name, _ = number
        open_category(page, category, page.tap_element)
        check_right_and_left(page, results, number, finger)
        focused = page.value(is_focused(control_of(name)))
        results.check(f"No focus in {name} by the drag of a finger", focused is False, f"the box has it: {focused}")


# Types the text into the box of the number in place of its number.
def type_over(page, name, text):
    page.value(f"{control_of(name)}.focus()")
    page.value(f"{control_of(name)}.select()")
    page.type_text(text)


# Types a number into one end of the range and drags the other end right after it with the tool, once for each end.
# Checks that both numbers count and which box then has the focus: the dragged one after a drag by the mouse, and the
# one with the entry after a drag by a finger.
def check_typed_drags(page, results, tool, keeps_focus):
    for typed, text, dragged, distance, expected in TYPED_DRAGS:
        for name, number in zip((GROUP_MINIMUM, GROUP_MAXIMUM), FIRST_RANGE, strict=True):
            type_over(page, name, str(number))
            page.press_key("Enter")

        check = f"{text} typed in {typed} before a drag of {dragged} by {tool.name}"
        start = middle_of(page, dragged)
        type_over(page, typed, text)
        tool.press(start)
        tool.move(Point(start.left + distance, start.top))
        tool.release()
        results.check_value(page, check, GROUP_RANGE, shown_range(expected))
        results.check_value(page, f"Focus after {check}", is_focused(control_of(typed if keeps_focus else dragged)),
            True)


# Drags a number to the right and back by a pen, and taps it with the pen.
def check_pen(page, results):
    pen = Pen(page)
    number = NUMBERS[0]
    open_category(page, number[0], page.tap_element)
    page.value(NOTE_POINTERS)
    check_right_and_left(page, results, number, pen)
    results.check_value(page, "Pointer of the drag by a pen", POINTER_KIND, "pen")
    check_typing(page, results, number, pen)


# Moves a finger up and then down on the box of a number of the open category. Checks that the page scrolls each time
# and that no number changes.
def check_scrolling(page, results):
    state = f"[{value_of(MIDDLE_NUMBER)}, {SAVED}]"
    before = page.value(state)

    for word, distance in (("up", -SWIPE), ("down", SWIPE)):
        start = middle_of(page, MIDDLE_NUMBER)
        page.drag_by_finger(start, Point(start.left + SLANT, start.top + distance))
        time.sleep(SETTLE_SECONDS)
        after = page.value(state)
        moved = page.area_of(control_of(MIDDLE_NUMBER)).center.top - start.top
        results.check(f"Page scrolled by a finger that moves {word} on a number",
            abs(moved) >= LEAST_SCROLL and moved * distance > 0, f"the box moved by {moved} pixels")
        results.check(f"Number kept by a finger that moves {word}", after == before,
            f"the number and the saved ones are {after}, before {before}")


# Taps the box of the number with the tool, types another number over it and presses Enter, and then does so with the
# number that it had. Safari on an iPhone would zoom in on a smaller text.
def check_typing(page, results, number, tool):
    _, name, saved = number
    box = control_of(name)
    middle = middle_of(page, name)
    page.value("document.activeElement.blur()")
    tool.tap(middle)
    before = page.value(value_of(name))
    results.check_value(page, f"Whole number selected by a tap of {tool.name}",
        f"[{is_focused(box)}, {box}.selectionStart, {box}.selectionEnd]", [True, 0, len(before)])
    check_text_size(page, results, f"Text size of a number under {tool.name}", box)

    for text in (TYPED, before):
        page.value(f"{box}.select()")
        page.type_text(text)
        page.press_key("Enter")
        results.check_value(page, f"{text} typed after a tap of {tool.name}", f"[{value_of(name)}, {saved}]",
            [text, json.loads(text)])


# Taps a switch, which turns it off, and its name, which turns it on again.
def check_switch(page, results):
    open_category(page, ADDITIONAL, page.tap_element)
    page.tap_element(shown(page, control_of(SWITCH)))
    results.check_value(page, "Switch turned off by a finger", SWITCH_STATE, [False, False])
    page.tap_element(shown(page, f"{control_of(SWITCH)}.labels[0]"))
    results.check_value(page, "Switch turned on by a finger on its name", SWITCH_STATE, [True, True])


# Runs every check of this file on the page.
def check_randomizer_touch(page, results):
    wait_for_start(page)
    open_randomizer(page, page.click_element)
    open_category(page, SPAWN_GROUPS, page.click_element)
    check_typed_drags(page, results, Mouse(page), keeps_focus=False)
    page.become_phone(*PHONE)
    page.wait_for(f"{IS_VISIBLE}({strip_of(PANEL)})", True)
    finger = Finger(page)
    check_finger_drags(page, results, finger)
    open_category(page, SPAWN_GROUPS, page.tap_element)
    check_typed_drags(page, results, finger, keeps_focus=True)
    number = NUMBERS[0]
    open_category(page, number[0], page.tap_element)
    check_scrolling(page, results)
    check_typing(page, results, number, finger)
    page.save_screenshot("Randomizer-number-typed-on-a-phone")
    check_pen(page, results)
    check_switch(page, results)
