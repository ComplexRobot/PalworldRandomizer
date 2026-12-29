# The check of the Randomizer Settings page with the keyboard alone in a real browser, for browser_subpath.py. In each
# category, the Tab key gives the focus to the main part of the page and then to each enabled control in it in the order
# of the page, and passes over the disabled ones. Each shows the focus and changes by its keys. With the game that the
# browser remembers, two categories have tools over the groups and a button at each group, which are controls here too.
# So is the button of each long description, also on a disabled row, whose ring goes around the description once it is
# open.
from browser_app import APP_RING, IS_INSIDE, TOLERANCE, is_focused, start_with_focus
from browser_category_parts import RANDOMIZER_CATEGORIES, category_button, check_category
from browser_contrast import LINE_CONTRAST, contrast_of
from browser_key_presses import press_to_next
from browser_member_parts import MEMBER_SEARCH, OPEN_GROUPS
from browser_page import AREA_IN_REACH, SHIFT
from browser_pages import SCROLLER
from browser_randomizer_looks import IS_DISABLED, SHOWN_COLOR, TRANSPARENT
from browser_randomizer_parts import (AREAS, BUTTON_SELECTOR, CATEGORY, CONTROLS, DISABLED, LONG_DESCRIPTION,
    NAME_OF, SPAWNS, open_randomizer)
from cases.randomizer_cases import LESS, MORE

# The function that gives the name of the control, which is the text of a button.
STOP_NAME_OF = f"(control => {NAME_OF}(control) ?? control.textContent)"

# The element with the focus, and its name when it is a control of the category, or null.
ACTIVE = "document.activeElement"
FOCUSED = f"({CATEGORY}.contains({ACTIVE}) ? {STOP_NAME_OF}({ACTIVE}) : null)"

# The names of the controls at which the Tab key stops: those that the page does not mark as disabled, and of the
# options of a group the chosen one. They stand in the order of the page, in which a control comes after each one that
# ends above it or stands left of it in the same line. The button of a description has the place of the description.
STOPS = f"""[...{CATEGORY}.querySelectorAll('input, select, button')]
    .filter(control => (control.matches('{BUTTON_SELECTOR}') || !{IS_DISABLED}(control))
        && (control.type !== 'radio' || control.checked))
    .map(control => [control, (control.closest('{LONG_DESCRIPTION}') ?? control).getBoundingClientRect()])
    .sort(([, first], [, second]) => first.bottom <= second.top ? -1 : second.bottom <= first.top ? 1
        : first.left - second.left)
    .map(([control]) => {STOP_NAME_OF}(control))"""

# What the element with the focus shows of it: whether the browser counts the focus as visible, the style and the width
# of the ring, whether the whole element lies in the window and nothing covers it, and the colors of the ring and of the
# page behind it. The button of an open description has to lie around it, and nothing may cover the middle of what the
# window shows of the description, which can be higher than the window.
RING = f"""(element => {{
    const isAroundText = description => {{
        const [own, whole] = [element, description].map(part => part.getBoundingClientRect());
        const view = {SCROLLER}.getBoundingClientRect();
        const [top, bottom] = [Math.max(whole.top, view.top), Math.min(whole.bottom, view.bottom)];
        return ['left', 'top', 'right', 'bottom'].every(side => Math.abs(own[side] - whole[side]) <= {TOLERANCE})
            && description.contains(document.elementFromPoint((whole.left + whole.right) / 2, (top + bottom) / 2));
    }};
    const isOpenDescription = element.matches('{BUTTON_SELECTOR}[aria-expanded="true"]');
    const {{ outlineStyle, outlineWidth, outlineColor }} = getComputedStyle(element);
    return [element.matches(':focus-visible'), outlineStyle, Number.parseFloat(outlineWidth),
        isOpenDescription ? isAroundText(element.closest('{LONG_DESCRIPTION}'))
            : {IS_INSIDE}(element) && {AREA_IN_REACH}(element) !== null,
        ...[outlineColor, '{TRANSPARENT}'].map(color => {SHOWN_COLOR}(color, element.parentElement))];
}})({ACTIVE})"""

# The width of the ring in CSS pixels.
RING_WIDTH = 2

# The kind of the element with the focus: checkbox, radio, text, search, button or select-one.
KIND = f"{ACTIVE}.type"

# The names of the options of the group of the option with the focus, from this one on and around to it again.
OPTIONS = f"""(() => {{
    const names = {CONTROLS}.filter(control => control.name === {ACTIVE}.name && control.type === 'radio'
        && !control.disabled).map({NAME_OF});
    const place = names.indexOf({NAME_OF}({ACTIVE}));
    return [...names.slice(place + 1), ...names.slice(0, place + 1)];
}})()"""

# The place of the choice of the dropdown with the focus, and that of its last choice.
CHOICE = f"{ACTIVE}.selectedIndex"
LAST_CHOICE = f"{ACTIVE}.options.length - 1"

# The number in the box with the focus, and the greatest one that it takes.
NUMBER = f"Number({ACTIVE}.value)"
GREATEST_NUMBER = f"Number({ACTIVE}.ariaValueMax)"

# A letter to search for.
SEARCHED = "a"

# The categories whose groups have lists of members.
LISTED = (AREAS, SPAWNS)


# What goes wrong when the presses of keys change the control with the focus. Beside each key stand the name of the
# control that then has the focus and the value that the expression then gives. Returns a list with the first press that
# leads to another name or value, or an empty list.
def wrong_presses(page, name, expression, presses):
    for key, expected in presses:
        page.press_key(key)

        if not page.waits_for(f"[{FOCUSED}, {expression}]", expected):
            return [f"{key} on {name} gives {page.described(f'[{FOCUSED}, {expression}]')}, expected {expected}"]

    return []


# Changes the value of the control of the name, which has the focus, by one step and back, with the keys that move it up
# and down. The step goes down when the value is the greatest one. Returns what goes wrong.
def step_faults(page, name, expression, greatest, up, down):
    value, last = page.value(f"[{expression}, {greatest}]")
    (there, back), step = ((up, down), 1) if value < last else ((down, up), -1)
    return wrong_presses(page, name, expression, [(there, [name, value + step]), (back, [name, value])])


# Types into the search box of the name, which has the focus, and empties it by its keys. Returns what goes wrong. The
# groups follow the box a little later, so this waits until they are open or closed as before the search.
def search_faults(page, name):
    opened = page.value(OPEN_GROUPS)
    page.type_text(SEARCHED)
    faults = wrong_presses(page, name, f"{ACTIVE}.value", [("ArrowLeft", [name, SEARCHED]), ("Delete", [name, ""])])
    page.wait_for(OPEN_GROUPS, opened)
    return faults


# What is wrong with the look of the control of the name, which has the focus.
def look_faults(page, name):
    is_visible, style, width, is_shown, ring, behind = page.value(RING)
    is_right = (is_visible and style == APP_RING and width >= RING_WIDTH and is_shown
        and contrast_of(ring, behind) >= LINE_CONTRAST)
    return [] if is_right else [f"{name}: visible focus {is_visible}, a ring that is {style} and {width} wide in "
        f"{ring} on {behind}, in the window {is_shown}"]


# Changes the control of the name, which has the focus, by its keys and back. Returns what goes wrong.
def change_faults(page, name):
    kind = page.value(KIND)

    if kind == "checkbox":
        is_on = page.value(f"{ACTIVE}.checked")
        return wrong_presses(page, name, f"{ACTIVE}.checked", [("Space", [name, not is_on]), ("Space", [name, is_on])])

    if kind == "radio":
        return wrong_presses(page, name, f"{ACTIVE}.checked",
            [("ArrowDown", [option, True]) for option in page.value(OPTIONS)])

    if kind == "button" and page.value(f"{ACTIVE}.role") == "checkbox":
        is_on = page.value(f"{ACTIVE}.ariaChecked")
        other = "false" if is_on == "true" else "true"
        return wrong_presses(page, name, f"{ACTIVE}.ariaChecked", [("Space", [name, other]), ("Enter", [name, is_on])])

    if kind == "button":
        # Of all buttons, only that of a description changes its name when it opens something.
        opened = name.replace(f"{MORE} ", f"{LESS} ", 1)
        faults = wrong_presses(page, name, f"{ACTIVE}.ariaExpanded", [("Space", [opened, "true"])])
        faults += look_faults(page, opened) if opened != name else []
        return faults + wrong_presses(page, name, f"{ACTIVE}.ariaExpanded",
            [("Enter", [name, "false"]), ("Enter", [opened, "true"]), ("Space", [name, "false"])])

    if kind == "search":
        return search_faults(page, name)

    if kind == "select-one":
        return step_faults(page, name, CHOICE, LAST_CHOICE, "ArrowDown", "ArrowUp")

    return step_faults(page, name, NUMBER, GREATEST_NUMBER, "ArrowUp", "ArrowDown")


# Goes with the Tab key from the last category of the list to the main part, which shows the category with the title,
# and through it. Checks that the focus takes each stop in its order, shows there and leaves the category after the last
# one, and that the keys change each control.
def check_stops(page, results, title):
    press_to_next(page, "Tab")
    results.check_value(page, f"Main part with {title} reached by Tab", is_focused(SCROLLER), True)
    stops = page.value(STOPS)
    reached, hidden, unchanged = [], [], []

    # The one stop more leads out of the category.
    for _ in range(len(stops) + 1):
        press_to_next(page, "Tab")
        name = page.value(FOCUSED)

        if name is None:
            break

        reached.append(name)
        hidden += look_faults(page, name)
        unchanged += change_faults(page, name)

    disabled = page.value(DISABLED)
    results.check(f"Controls of {title} reached by Tab", reached == stops and len(stops) > 0,
        f"the focus went to {reached}, expected {stops} without the disabled {disabled}")
    results.check(f"Focus shown on each control of {title}", not hidden, f"wrong ones: {hidden}")
    results.check(f"Controls of {title} changed by keys", not unchanged, f"wrong ones: {unchanged}")


# Checks that Shift and Tab go from the first control of the last category, which is open, to the main part and back to
# the list.
def check_way_back(page, results, last):
    page.value(f"{CONTROLS}.find(control => !control.disabled).focus()")
    press_to_next(page, "Tab", SHIFT)
    results.check_value(page, f"Main part with {last} reached by Shift+Tab", is_focused(SCROLLER), True)
    press_to_next(page, "Tab", SHIFT)
    results.check_value(page, f"List reached from the main part with {last} by Shift+Tab",
        is_focused(category_button(last)), True)


# Runs the check of this file on the page once the app runs. The keyboard opens each category in the list.
def check_randomizer_keyboard(page, results):
    start_with_focus(page)
    open_randomizer(page, page.click_element)
    *_, last = RANDOMIZER_CATEGORIES

    for place, title in enumerate(RANDOMIZER_CATEGORIES):
        page.value(f"{category_button(title)}.focus()")
        page.press_key("Enter")
        check_category(page, results, f"{title} opened by Enter", title)

        for _ in RANDOMIZER_CATEGORIES[place + 1:]:
            press_to_next(page, "Tab")

        page.wait_for(is_focused(category_button(last)), True)

        if title in LISTED:
            page.wait_for(f"{MEMBER_SEARCH} !== null", True)

        check_stops(page, results, title)

    check_way_back(page, results, last)
    page.save_screenshot("Randomizer-by-keyboard")
