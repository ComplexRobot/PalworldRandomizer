# The presses of keys one after the other, with a check of what the page shows after each, for the checks of the browser
# app.
from browser_page import CONTROL, SHIFT

# The name of each modifier key in a message, by its flag.
MODIFIER_NAMES = {0: "", CONTROL: "Control+", SHIFT: "Shift+"}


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
