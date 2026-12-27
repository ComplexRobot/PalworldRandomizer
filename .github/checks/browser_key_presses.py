# The presses of keys one after the other, with a check of what the page shows after each or until the page shows
# something, for the checks of the browser app.
from browser_page import CONTROL, SHIFT

# How many times at most a step is repeated, such as the press of a key or a turn of the wheel.
MOST_STEPS = 20

# The element that had the focus before a key went down, which the page keeps meanwhile.
FOCUSED_BEFORE = "globalThis.browserCheckFocusedBefore"

# The name of each modifier key in a message, by its flag.
MODIFIER_NAMES = {0: "", CONTROL: "Control+", SHIFT: "Shift+"}


# Repeats the step until the expression gives True, for MOST_STEPS steps at most, and fails when it never does. Each
# step waits for its own effect, so that no slow page gets one step too many.
def repeat_until(page, expression, step):
    for _ in range(MOST_STEPS):
        if page.value(expression):
            return

        step()

    page.wait_for(expression, True)


# Presses the key, and waits until the focus is on another element.
def press_to_next(page, key, modifiers=0):
    page.value(f"void ({FOCUSED_BEFORE} = document.activeElement)")
    page.press_key(key, modifiers)
    page.wait_for(f"document.activeElement !== {FOCUSED_BEFORE}", True)


# Makes the key presses and checks under the name that the expression gives the state of each one after it. A press is
# the key, its modifier flags, the state after it and, for a screenshot of that state, its name. Stops at the first
# press that does not bring its state.
def check_key_presses(page, results, name, expression, presses):
    for key, modifiers, state, *screenshots in presses:
        page.press_key(key, modifiers)

        if not page.waits_for(expression, state):
            results.check(name, False, f"after {MODIFIER_NAMES[modifiers]}{key} the page is in the state "
                f"{page.described(expression)} and not {state}")
            return

        for screenshot in screenshots:
            page.save_screenshot(screenshot)

    results.check(name, True, f"the page went through the state of each of the {len(presses)} presses")
