from collections.abc import Callable

from cases.case_context import CaseContext
from cases.scrolling import scroll_to_dropdown
from driver.control import Control
from driver.key import Key

# Scrolls to the dropdown with the label, and returns it.
type ScrollToDropdown = Callable[[CaseContext, str], Control]


# Chooses the choice in the dropdown with the label, as a user does: scrolls to the dropdown, which lies on the Settings
# page unless another scroll_to finds and returns it, opens its list by a click, presses the first letter of the choice,
# with which no other choice begins, and then Enter, which closes the list. Requires that the click alone changes
# nothing. In the desktop app on Linux and on macOS, the driver does not know whether the list is open, and there only
# the time of that check lets it open.
def choose_in_dropdown(context: CaseContext, label: str, choice: str,
    scroll_to: ScrollToDropdown = scroll_to_dropdown) -> None:
    dropdown = _dropdown_at_rest(context, label, scroll_to)
    click = f"click the dropdown {label!r}"
    choose = f"choose {choice!r} in the dropdown"
    context.actions.click(dropdown.bounds.center)
    context.hold(click, f"{dropdown.value!r} still chosen", lambda: _read_dropdown(context, click, label).value,
        lambda value: value == dropdown.value)
    _wait_for_list(context, click, label, True)
    context.actions.press_keys(choice[0].lower())
    context.actions.press_keys(Key.ENTER)
    context.wait(choose, f"the dropdown {label!r} with {choice!r}",
        lambda: context.locators().dropdown(label).value, lambda value: value == choice)
    _wait_for_list(context, choose, label, False)


# Scrolls to the dropdown, and returns it once a hold left it at its place. Half a second after the last turn of the
# wheel, Chrome ends the scrolling and closes each open list, also one that opened after that turn.
def _dropdown_at_rest(context: CaseContext, label: str, scroll_to: ScrollToDropdown) -> Control:
    dropdown = scroll_to(context, label)
    step = f"scroll to the dropdown {label!r}"

    while True:
        context.hold(step, "the dropdown on the page", lambda: _read_dropdown(context, step, label), lambda _: True)
        before, dropdown = dropdown, scroll_to(context, label)

        if dropdown.bounds == before.bounds:
            return dropdown


# The dropdown as it is now. Reads again after a read that finds none, because the app can list no control for a moment
# while a list opens or closes.
def _read_dropdown(context: CaseContext, step: str, label: str) -> Control:
    return context.wait(step, f"the dropdown {label!r}", lambda: context.locators().dropdown(label), lambda _: True)


# Requires that the step left the list of the dropdown open or closed, unless the driver does not know it.
def _wait_for_list(context: CaseContext, step: str, label: str, is_open: bool) -> None:
    context.wait(step, f"the list of the dropdown {label!r} {'open' if is_open else 'closed'}",
        lambda: context.locators().dropdown(label).expanded, lambda expanded: expanded in (is_open, None))
