# The checks of the selected number on the Randomizer Settings page in a real browser, for browser_subpath.py. While a
# number box has the focus and holds no unfinished entry, its whole number is selected, so that a typed number replaces
# it. That holds after a click that ends an entry in another box, after a click on the name of a row or on a caption,
# after a drag, also of a weight and of one that Escape took back, and after the keys that end an entry or change the
# number. While the button is down in a drag, no text is selected. The mouse sends real clicks and drags.
from browser_app import wait_for_start
from browser_page import shown
from browser_randomizer_parts import (COUNTS, DRAG, DRAG_STEPS, GROUP_MAXIMUM, GROUP_MINIMUM, GROUP_RANGE,
    PROBABILITY, SPAWN_GROUPS, WEIGHTS, control_of, middle_of, open_category, open_randomizer, shown_range, value_of)
from driver.point import Point

# Numbers with a label: the name of a row and a caption in a row. Each comes with its category.
LABELED = ((COUNTS, "Overworld"), (SPAWN_GROUPS, GROUP_MAXIMUM))

# The numbers that the checks drag, each with its category: one of its own and one of a list.
DRAGGED = ((COUNTS, "Dungeon"), (PROBABILITY, WEIGHTS[0]))

# What the checks type into a number, and the numbers that the keys then give.
TYPED = "9"
KEY_NUMBERS = (("ArrowUp", "10"), ("ArrowDown", TYPED), ("Escape", TYPED))

# The range that check_range types end by end.
TYPED_RANGE = (5, 8)


# The expression that gives the number of the name, and the text that is selected in its box while it has the focus.
def selection_of(name):
    return (f"(box => [box.value, box === document.activeElement"
        f" ? box.value.slice(box.selectionStart, box.selectionEnd) : null])({control_of(name)})")


# Makes the check that the box of the name has the focus and the number, all of which is selected.
def check_selected(page, results, check, name, number):
    results.check_value(page, check, selection_of(name), [number, number])


# Types the number over that of the box with the focus, and checks that it alone counts and is then selected. The state
# names what came before in the name of the check.
def check_typed(page, results, state, name, number=TYPED):
    page.type_text(number)
    page.press_key("Enter")
    check_selected(page, results, f"{number} typed {state}", name, number)


# Types the minimum of the range of 1 to 3, clicks its maximum, which that entry changes, and types the maximum.
def check_range(page, results):
    least, greatest = map(str, TYPED_RANGE)
    open_category(page, SPAWN_GROUPS, page.click_element)
    page.click_element(shown(page, control_of(GROUP_MINIMUM)))
    page.type_text(least)
    page.click_element(control_of(GROUP_MAXIMUM))
    check_selected(page, results, "Number selected by a click that ends another entry", GROUP_MAXIMUM, least)
    check_typed(page, results, "after a click that ends another entry", GROUP_MAXIMUM, greatest)
    results.check_value(page, "Range typed end by end", GROUP_RANGE, shown_range(TYPED_RANGE))


# Clicks the name of a row and a caption, and types a number after each click.
def check_labels(page, results):
    for category, name in LABELED:
        open_category(page, category, page.click_element)
        number = page.value(value_of(name))
        page.click_element(shown(page, f"{control_of(name)}.labels[0]"))
        check_selected(page, results, f"Number selected by a click on the label of {name}", name, number)
        check_typed(page, results, f"after a click on the label of {name}", name)


# Drags the number to the right, and then to the left until Escape takes that back. Checks that nothing is selected
# while the button is down and that the whole number is after each release. Then types a number and presses keys.
def check_drags(page, results):
    for category, name in DRAGGED:
        open_category(page, category, page.click_element)
        start = middle_of(page, name)
        right, left = (Point(start.left + distance, start.top) for distance in (DRAG, -DRAG))
        number = str(int(page.value(value_of(name))) + DRAG_STEPS)
        page.press(start)
        page.drag(right)
        results.check_value(page, f"Nothing selected in a drag of {name}", selection_of(name), [number, ""])
        page.release(right)
        check_selected(page, results, f"Number selected after a drag of {name}", name, number)
        page.press(start)
        page.drag(left)
        results.check_value(page, f"Nothing selected in a drag of {name} to the left", selection_of(name),
            [str(int(number) - DRAG_STEPS), ""])
        page.press_key("Escape")
        results.check_value(page, f"Nothing selected after Escape in a drag of {name}", selection_of(name),
            [number, ""])
        page.release(left)
        check_selected(page, results, f"Number selected after Escape and the release of {name}", name, number)
        check_typed(page, results, f"after a drag of {name}", name)

        for key, expected in KEY_NUMBERS:
            page.press_key(key)
            check_selected(page, results, f"Number selected after {key} in {name}", name, expected)


# Runs every check of this file on the page.
def check_randomizer_typing(page, results):
    wait_for_start(page)
    open_randomizer(page, page.click_element)
    check_range(page, results)
    check_labels(page, results)
    check_drags(page, results)
