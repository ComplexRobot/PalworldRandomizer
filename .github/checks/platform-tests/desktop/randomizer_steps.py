from cases.case_context import CaseContext
from cases.new_tab_page import RANDOMIZER_PAGE
from cases.scrolling import scroll_to
from driver.control import Control
from driver.key import Key

# The names of the number and of the switch in the first row of ADDITIONAL_SETTINGS, which the tests change.
SEED = "Random Seed: Seed"
SEED_LOCK = "Random Seed: Lock Seed"


# Opens the page from the New Tab page. It shows its first category.
def open_randomizer_page(context: CaseContext) -> None:
    context.click_button("show the New Tab page", RANDOMIZER_PAGE)


# Opens the category of the page.
def open_category(context: CaseContext, category: str) -> None:
    context.click_button(f"look for {category!r}", category)


# Types the number in the place of the one in the number box with the label, which a click on the box selects, and
# presses Enter, at which it counts.
def enter_number(context: CaseContext, label: str, number: int) -> None:
    context.actions.click(_scroll_to_number_box(context, label).bounds.center)
    context.wait(f"click {label!r}", "the number box with the keys", lambda: context.locators().number_box(label),
        lambda box: box.focused)
    context.actions.type_text(str(number))
    context.actions.press_keys(Key.ENTER)
    require_number(context, f"type {number} and press Enter", label, number)


# Clicks the switch with the label, and requires that this turned it on or off as told.
def turn_switch(context: CaseContext, label: str, is_on: bool) -> None:
    context.actions.click(_scroll_to_switch(context, label).bounds.center)
    require_switch(context, f"click {label!r}", label, is_on)


# Requires that the step left the number box with the label holding the number.
def require_number(context: CaseContext, step: str, label: str, number: int) -> None:
    context.wait(step, f"the number box {label!r} with {number}", lambda: context.locators().number_box(label).value,
        lambda value: value == str(number))


# Requires that the step left the switch with the label on or off, as told.
def require_switch(context: CaseContext, step: str, label: str, is_on: bool) -> None:
    context.wait(step, f"the switch {label!r} {'on' if is_on else 'off'}",
        lambda: context.locators().switch(label).selected, lambda selected: selected == is_on)


# Scrolls to the number box with the label, as scroll_to does.
def _scroll_to_number_box(context: CaseContext, label: str) -> Control:
    return scroll_to(context, "number box", label, lambda locators: locators.number_box(label), title=RANDOMIZER_PAGE)


# Scrolls to the switch with the label, as scroll_to does.
def _scroll_to_switch(context: CaseContext, label: str) -> Control:
    return scroll_to(context, "switch", label, lambda locators: locators.switch(label), title=RANDOMIZER_PAGE)
