from cases.case import Case
from cases.case_context import CaseContext
from cases.new_tab_page import FOUND_PAGE, FOUND_PANEL, SEARCH
from driver.control import Control
from driver.role import Role

# The name of the button that hides the panel of FOUND_PAGE. The strip of the hidden panel goes by the panel's title.
HIDE_PANEL = f"Hide {FOUND_PANEL}"

# The key that presses the button with the keys.
SPACE = " "

# How far the button of an opened panel may lie from its place before, in pixels of the screen.
TOLERANCE = 1


# A click on the button of a panel hides it and leaves a strip with its title, which gets the keys. The key Space on the
# strip opens the panel in its former size, and so does a click on the strip after another click on the button.
def hidden_panel_opens_again(context: CaseContext) -> None:
    context.type_in_search(SEARCH)
    page_button, = context.wait(f"type {SEARCH!r}", f"a button {FOUND_PAGE!r}",
        lambda: _buttons(context, FOUND_PAGE), lambda buttons: len(buttons) == 1)
    context.actions.click(page_button.bounds.center)
    hide_button, = context.settle("click the page button", "the panel open", lambda: _panel_buttons(context),
        lambda buttons: [button.name for button in buttons] == [HIDE_PANEL])
    _hide_panel(context, hide_button)
    context.actions.press_keys(SPACE)
    _wait_opened(context, "press Space on the strip", hide_button)
    strip = _hide_panel(context, hide_button)
    context.actions.click(strip.bounds.center)
    _wait_opened(context, "click the strip", hide_button)


# Clicks the button that hides the panel, requires the strip with the keys in its place and returns the strip.
def _hide_panel(context: CaseContext, hide_button: Control) -> Control:
    context.actions.click(hide_button.bounds.center)
    strip, = context.settle(f"click {HIDE_PANEL!r}", "the strip of the panel with the keys",
        lambda: _panel_buttons(context),
        lambda buttons: [(button.name, button.focused) for button in buttons] == [(FOUND_PANEL, True)])
    return strip


# Requires that the step opened the panel in its former size, with its button at the place before and with the keys.
def _wait_opened(context: CaseContext, step: str, before: Control) -> None:
    context.settle(step, "the panel open in its former size, its button with the keys",
        lambda: _panel_buttons(context), lambda buttons: len(buttons) == 1 and buttons[0].name == HIDE_PANEL
            and buttons[0].focused and _is_near(buttons[0], before))


# Whether the control lies at the place of the other one.
def _is_near(control: Control, other: Control) -> bool:
    place, before = control.bounds.center, other.bounds.center
    return max(abs(place.left - before.left), abs(place.top - before.top)) <= TOLERANCE


# The button that hides the panel, or the strip of the hidden panel.
def _panel_buttons(context: CaseContext) -> list[Control]:
    return _buttons(context, HIDE_PANEL, FOUND_PANEL)


# The buttons that have one of the names.
def _buttons(context: CaseContext, *names: str) -> list[Control]:
    locators = context.locators()
    return [control for name in names for control in locators.named(name) if control.role is Role.BUTTON]


# The case of the panels, the same on every target.
PANEL_CASES = (Case("A panel hides to a strip, which opens it again", hidden_panel_opens_again),)
