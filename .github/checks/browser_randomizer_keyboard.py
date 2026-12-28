# The check of the Randomizer Settings page with the keyboard alone in a real browser, for browser_subpath.py. In each
# category, the Tab key gives the focus to the category itself and then to each enabled control in the order of the
# page, and passes over the disabled ones. Each shows the focus and changes by its keys.
from browser_app import IS_INSIDE, is_focused, start_with_focus
from browser_category_parts import RANDOMIZER_CATEGORIES, category_button, check_category
from browser_contrast import LINE_CONTRAST, contrast_of
from browser_key_presses import press_to_next
from browser_page import AREA_IN_REACH, SHIFT
from browser_pages import SCROLLER
from browser_randomizer_looks import IS_DISABLED, SHOWN_COLOR
from browser_randomizer_parts import CATEGORY, CONTROLS, DISABLED, NAME_OF, open_randomizer

# The element with the focus, and its name when it is a control of the category, or null.
ACTIVE = "document.activeElement"
FOCUSED = f"({CATEGORY}.contains({ACTIVE}) ? {NAME_OF}({ACTIVE}) : null)"

# The names of the controls at which the Tab key stops: those that the page does not mark as disabled, and of the
# options of a group the chosen one. They stand in the order of the page, in which a control comes after each one that
# ends above it or stands left of it in the same line.
STOPS = f"""{CONTROLS}.filter(control => !{IS_DISABLED}(control) && (control.type !== 'radio' || control.checked))
    .map(control => [control, control.getBoundingClientRect()])
    .sort(([, first], [, second]) => first.bottom <= second.top ? -1 : second.bottom <= first.top ? 1
        : first.left - second.left)
    .map(([control]) => {NAME_OF}(control))"""

# What the element with the focus shows of it: whether the browser counts the focus as visible, the style and the width
# of the ring, whether the whole element lies in the window and nothing covers it, and the colors of the ring and of the
# page behind it.
RING = f"""(element => {{
    const {{ outlineStyle, outlineWidth, outlineColor }} = getComputedStyle(element);
    return [element.matches(':focus-visible'), outlineStyle, Number.parseFloat(outlineWidth),
        {IS_INSIDE}(element) && {AREA_IN_REACH}(element) !== null,
        ...[outlineColor, 'rgba(0, 0, 0, 0)'].map(color => {SHOWN_COLOR}(color, element.parentElement))];
}})({ACTIVE})"""

# The width of the ring in CSS pixels.
RING_WIDTH = 2

# The kind of the element with the focus: checkbox, radio, text or select-one.
KIND = f"{ACTIVE}.type"

# The names of the options of the group of the option with the focus, from this one on and around to it again.
OPTIONS = f"""(() => {{
    const names = {CONTROLS}.filter(control => control.name === {ACTIVE}.name && control.type === 'radio'
        && !control.disabled).map({NAME_OF});
    const place = names.indexOf({NAME_OF}({ACTIVE}));
    return [...names.slice(place + 1), ...names.slice(0, place + 1)];
}})()"""

# The place of the choice of the dropdown with the focus, and how many choices it has.
CHOICE = f"[{ACTIVE}.selectedIndex, {ACTIVE}.options.length]"

# The number in the box with the focus, and the greatest one that it takes.
NUMBER = f"[{ACTIVE}.value, {ACTIVE}.ariaValueMax].map(Number)"


# What goes wrong when the presses of keys change the control with the focus: each press gives the expression the value
# beside it. Returns a list with the first press that does not, or an empty one.
def wrong_presses(page, name, expression, presses):
    for key, expected in presses:
        page.press_key(key)

        if not page.waits_for(f"[{FOCUSED}, {expression}]", expected):
            return [f"{key} on {name} gives {page.described(f'[{FOCUSED}, {expression}]')}, expected {expected}"]

    return []


# Changes the control of the name, which has the focus, by its keys and back. Returns what goes wrong.
def change_faults(page, name):
    kind = page.value(KIND)

    if kind == "checkbox":
        is_on = page.value(f"{ACTIVE}.checked")
        return wrong_presses(page, name, f"{ACTIVE}.checked", [("Space", [name, not is_on]), ("Space", [name, is_on])])

    if kind == "radio":
        return wrong_presses(page, name, f"{ACTIVE}.checked",
            [("ArrowDown", [option, True]) for option in page.value(OPTIONS)])

    if kind == "select-one":
        place, count = page.value(CHOICE)
        keys = ("ArrowDown", "ArrowUp") if place + 1 < count else ("ArrowUp", "ArrowDown")
        other = place + 1 if place + 1 < count else place - 1
        return wrong_presses(page, name, f"{ACTIVE}.selectedIndex",
            [(keys[0], [name, other]), (keys[1], [name, place])])

    number, greatest = page.value(NUMBER)
    keys, step = (("ArrowUp", "ArrowDown"), 1) if number < greatest else (("ArrowDown", "ArrowUp"), -1)
    return wrong_presses(page, name, f"Number({ACTIVE}.value)", [(keys[0], [name, number + step]),
        (keys[1], [name, number])])


# What is wrong with the look of the control of the name, which has the focus.
def look_faults(page, name):
    is_visible, style, width, is_shown, ring, behind = page.value(RING)
    is_right = (is_visible and style == "solid" and width >= RING_WIDTH and is_shown
        and contrast_of(ring, behind) >= LINE_CONTRAST)
    return [] if is_right else [f"{name}: visible focus {is_visible}, a ring that is {style} and {width} wide in "
        f"{ring} on {behind}, in the window {is_shown}"]


# Goes with the Tab key from the last category of the list to the open one and through it. Checks that the focus takes
# each stop in its order, shows there and leaves the category after the last one, and that the keys change each control.
def check_stops(page, results, title):
    press_to_next(page, "Tab")
    results.check_value(page, f"{title} reached by Tab", is_focused(SCROLLER), True)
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


# Checks that Shift and Tab go from the first control of the open category to the category itself and back to the list.
def check_way_back(page, results, title, last):
    page.value(f"{CONTROLS}.find(control => !control.disabled).focus()")
    press_to_next(page, "Tab", SHIFT)
    results.check_value(page, f"{title} reached by Shift+Tab", is_focused(SCROLLER), True)
    press_to_next(page, "Tab", SHIFT)
    results.check_value(page, f"List reached from {title} by Shift+Tab", f"{ACTIVE} === {category_button(last)}", True)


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

        page.wait_for(f"{ACTIVE} === {category_button(last)}", True)
        check_stops(page, results, title)

    check_way_back(page, results, last, last)
    page.save_screenshot("Randomizer-by-keyboard")
