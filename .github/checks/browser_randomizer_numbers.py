# The checks of the numbers of the Randomizer Settings page under a finger and a pen, in a real browser, for
# browser_subpath.py. They run on a phone. A finger and a pen change a number by a sideways drag, a finger that moves up
# or down scrolls the page and changes nothing, and a tap lets the user type. A number that the user typed without
# leaving its box counts before the drag of another one, by a finger and, on the page before it becomes that of a phone,
# by the mouse. Each check reads the number in its box and the one that the browser keeps for the next start.
import json
import time

from browser_app import IS_VISIBLE, SETTLE_SECONDS, is_focused, wait_for_start
from browser_page import shown
from browser_pages import UNZOOMED_TEXT_SIZE
from browser_panel_parts import strip_of
from browser_pen import Pen
from browser_randomizer_parts import (COUNTS, PROBABILITY, SAVED, SPAWN_GROUPS, SPAWNS, control_of, open_category,
    open_randomizer, saved_value, value_of)
from browser_text_size import PHONE
from cases.border_cases import PANEL
from driver.point import Point

# The numbers that the drags change, each with its category, its name, its internal name, its value at first and the
# expression that gives the saved one. The first one is a number of its own and the other one of a list.
FIRST_WEIGHT = f"({saved_value('WeightCustom')})?.[1] ?? null"
NUMBERS = ((COUNTS, "Overworld", 100, saved_value("FieldCount")),
    (PROBABILITY, "Weight Of Each Rarity: Rarity 1", 60, FIRST_WEIGHT))

# A number in the middle of the first of the two categories, from which the page scrolls up and down.
MIDDLE_NUMBER = "Predator"

# How far a drag goes sideways, in CSS pixels, and by how much it changes a number.
DRAG = 40
DRAG_STEPS = 8

# The two ends of a range, their values at first, and the expression that gives what their boxes show and what the
# browser keeps.
MINIMUM = "Randomized Group Size: Minimum"
MAXIMUM = "Randomized Group Size: Maximum"
FIRST_RANGE = (1, 3)
RANGE = f"[{value_of(MINIMUM)}, {value_of(MAXIMUM)}, {saved_value('GroupMin')}, {saved_value('GroupMax')}]"

# A number typed into one end of the range and the drag of the other one right after it: the end with the entry, the
# text, the dragged end, how far the drag goes in CSS pixels, and the range after it. The first drag has 3 steps and the
# other one 7.
TYPED_DRAGS = ((MINIMUM, "10", MAXIMUM, 20, (10, 13)), (MAXIMUM, "20", MINIMUM, 36, (8, 20)))

# How far a finger goes across and down when it scrolls, and the least that the page then moves, in CSS pixels.
SLANT = 4
SWIPE = 120
LEAST_SCROLL = 60

# What the user types into a box.
TYPED = "57"

# A switch that is on at first.
SWITCH = "Pals"

# Notes the kind of the pointer of each press.
POINTER_KIND = "globalThis.browserCheckPointer"
NOTE_POINTERS = (f"document.addEventListener('pointerdown', event => {{ {POINTER_KIND} = event.pointerType; }},"
    " { capture: true })")


# The middle of the box of the number once it lies in the middle of the page.
def middle_of(page, name):
    page.value(f"{control_of(name)}.scrollIntoView({{ block: 'center' }})")
    return page.area_of(control_of(name)).center


# Drags the number by the distance with the way to press, move and release. Checks that the box shows the new number
# before the release, that the browser keeps it only after that, and that the box does not take the focus of a finger.
def check_drag(page, results, title, number, distance, tool):
    _, name, _, saved = number
    kept = page.value(saved)
    before = int(page.value(value_of(name)))
    expected = before + (DRAG_STEPS if distance > 0 else -DRAG_STEPS)
    press, move, release = tool
    start = middle_of(page, name)
    end = Point(start.left + distance, start.top)
    press(start)
    move(start, end)
    results.check_value(page, f"{title} shows its number", value_of(name), str(expected))
    during = page.value(saved)
    results.check(f"{title} saves nothing before its end", during == kept,
        f"the browser keeps {during}, before the drag {kept}")
    release(end)
    results.check_value(page, f"{title} changes the number", f"[{value_of(name)}, {saved}]", [str(expected), expected])


# The way to press, move and release a finger.
def finger_of(page):
    return page.put_finger, page.move_finger, lambda end: page.lift_finger()


# Drags each number to the right and back by a finger, which leaves the focus where it was.
def check_finger_drags(page, results):
    tool = finger_of(page)

    for number in NUMBERS:
        category, name, *_ = number
        open_category(page, category, page.tap_element)
        check_drag(page, results, f"Drag of {name} to the right by a finger", number, DRAG, tool)
        check_drag(page, results, f"Drag of {name} to the left by a finger", number, -DRAG, tool)
        focused = page.value(is_focused(control_of(name)))
        results.check(f"No focus in {name} by the drag of a finger", focused is False, f"the box has it: {focused}")


# What RANGE gives for the range once the browser keeps it.
def shown_range(ends):
    return [*map(str, ends), *ends]


# Types the text into the box of the number in place of its number.
def type_over(page, name, text):
    page.value(f"{control_of(name)}.focus()")
    page.value(f"{control_of(name)}.select()")
    page.type_text(text)


# Types a number into one end of the range and drags the other end right after it, with the way to press, move and
# release, once for each end. Checks that both numbers count and which box then has the focus: the dragged one after a
# drag by the mouse, and the one with the entry after a drag by a finger.
def check_typed_drags(page, results, word, tool, keeps_focus):
    press, move, release = tool

    for typed, text, dragged, distance, expected in TYPED_DRAGS:
        for name, number in zip((MINIMUM, MAXIMUM), FIRST_RANGE, strict=True):
            type_over(page, name, str(number))
            page.press_key("Enter")

        title = f"{text} typed in {typed} before a drag of {dragged} by {word}"
        start = middle_of(page, dragged)
        end = Point(start.left + distance, start.top)
        type_over(page, typed, text)
        press(start)
        move(start, end)
        release(end)
        results.check_value(page, title, RANGE, shown_range(expected))
        results.check_value(page, f"Focus after {title}", is_focused(control_of(typed if keeps_focus else dragged)),
            True)


# Drags a number to the right and back by a pen, and taps it with the pen.
def check_pen(page, results):
    pen = Pen(page)
    tool = (pen.press, lambda start, end: pen.move(end), pen.release)
    number = NUMBERS[0]
    category, name, *_ = number
    open_category(page, category, page.tap_element)
    page.value(NOTE_POINTERS)
    check_drag(page, results, f"Drag of {name} to the right by a pen", number, DRAG, tool)
    results.check_value(page, "Pointer of the drag by a pen", POINTER_KIND, "pen")
    check_drag(page, results, f"Drag of {name} to the left by a pen", number, -DRAG, tool)
    middle = middle_of(page, name)
    check_typing(page, results, number, "a pen", lambda: (pen.press(middle), pen.release(middle)))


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


# Taps the box of the number, types another number over it and presses Enter. Safari on an iPhone would zoom in on a
# smaller text.
def check_typing(page, results, number, tool, tap):
    _, name, first, saved = number
    box = control_of(name)
    page.value("document.activeElement.blur()")
    tap()
    length = len(page.value(value_of(name)))
    results.check_value(page, f"Whole number selected by a tap of {tool}",
        f"[{is_focused(box)}, {box}.selectionStart, {box}.selectionEnd]", [True, 0, length])
    size = page.value(f"Number.parseFloat(getComputedStyle({box}).fontSize)")
    results.check(f"Text size of a number under {tool}", size >= UNZOOMED_TEXT_SIZE,
        f"the text is {size} pixels large, expected at least {UNZOOMED_TEXT_SIZE}")

    for text in (TYPED, str(first)):
        page.value(f"{box}.select()")
        page.type_text(text)
        page.press_key("Enter")
        results.check_value(page, f"{text} typed after a tap of {tool}", f"[{value_of(name)}, {saved}]",
            [text, json.loads(text)])


# Taps a switch, which turns it off, and its name, which turns it on again.
def check_switch(page, results):
    open_category(page, SPAWNS, page.tap_element)
    page.tap_element(shown(page, control_of(SWITCH)))
    results.check_value(page, "Switch turned off by a finger", f"[{value_of(SWITCH)}, {saved_value('SpawnPals')}]",
        [False, False])
    page.tap_element(shown(page, f"{control_of(SWITCH)}.labels[0]"))
    results.check_value(page, "Switch turned on by a finger on its name",
        f"[{value_of(SWITCH)}, {saved_value('SpawnPals')}]", [True, True])


# Runs every check of this file on the page.
def check_randomizer_numbers(page, results):
    wait_for_start(page)
    open_randomizer(page, page.click_element)
    open_category(page, SPAWN_GROUPS, page.click_element)
    mouse = (page.press, lambda start, end: page.drag(end), page.release)
    check_typed_drags(page, results, "the mouse", mouse, keeps_focus=False)
    page.become_phone(*PHONE)
    page.wait_for(f"{IS_VISIBLE}({strip_of(PANEL)})", True)
    check_finger_drags(page, results)
    open_category(page, SPAWN_GROUPS, page.tap_element)
    check_typed_drags(page, results, "a finger", finger_of(page), keeps_focus=True)
    number = NUMBERS[0]
    open_category(page, number[0], page.tap_element)
    check_scrolling(page, results)
    middle = middle_of(page, number[1])
    check_typing(page, results, number, "a finger", lambda: page.tap(middle))
    page.save_screenshot("Randomizer-number-typed-on-a-phone")
    check_pen(page, results)
    check_switch(page, results)
