from cases.case import Case
from cases.case_context import CaseContext
from cases.new_tab_page import FOUND_PANEL
from cases.panel_page import buttons_named, open_page_with_a_panel
from driver.control import Control

# The name of the button that hides the panel of FOUND_PAGE. The strip of the hidden panel goes by the panel's title.
HIDE_PANEL = f"Hide {FOUND_PANEL}"

# The key that presses the button with the keys, and the step that opens the panel with it.
SPACE = " "
PRESS_SPACE = "press Space on the strip"

# How far the button of an opened panel may lie from its place before, in pixels of the screen.
TOLERANCE = 1


# A click on the button of a panel hides it and leaves a strip with its title, which gets the keys. The key Space on the
# strip opens the panel in its former size, and so does a click on the strip after another click on the button.
def hidden_panel_opens_again(context: CaseContext) -> None:
    hide_button = open_panel(context)
    hide_panel(context, hide_button)
    context.actions.press_keys(SPACE)
    wait_opened(context, PRESS_SPACE, hide_button)
    strip = hide_panel(context, hide_button)
    context.actions.click(strip.bounds.center)
    wait_opened(context, "click the strip", hide_button)


# Opens the page with the panel and returns the button that hides the panel.
def open_panel(context: CaseContext) -> Control:
    open_page_with_a_panel(context)
    hide_button, = context.settle("click the page button", "the panel open", lambda: _panel_buttons(context),
        lambda buttons: [button.name for button in buttons] == [HIDE_PANEL])
    return hide_button


# Clicks the button that hides the panel, requires the strip with the keys in its place and returns the strip.
def hide_panel(context: CaseContext, hide_button: Control) -> Control:
    context.actions.click(hide_button.bounds.center)
    return wait_hidden(context, f"click {HIDE_PANEL!r}")


# Requires that the step hid the panel and left its strip with the keys in its place, and returns the strip.
def wait_hidden(context: CaseContext, step: str) -> Control:
    strip, = context.settle(step, "the strip of the panel with the keys", lambda: _panel_buttons(context),
        lambda buttons: [(button.name, button.focused) for button in buttons] == [(FOUND_PANEL, True)])
    return strip


# Requires that the step opened the panel in its former size, with its button at the place before and with the keys.
def wait_opened(context: CaseContext, step: str, before: Control) -> None:
    context.settle(step, "the panel open in its former size, its button with the keys",
        lambda: _panel_buttons(context), lambda buttons: len(buttons) == 1 and buttons[0].name == HIDE_PANEL
            and buttons[0].focused and _is_near(buttons[0], before))


# Whether the control lies at the place of the other one.
def _is_near(control: Control, other: Control) -> bool:
    place, before = control.bounds.center, other.bounds.center
    return max(abs(place.left - before.left), abs(place.top - before.top)) <= TOLERANCE


# The button that hides the panel, or the strip of the hidden panel.
def _panel_buttons(context: CaseContext) -> list[Control]:
    return buttons_named(context, HIDE_PANEL, FOUND_PANEL)


# The case of the panels, the same on every target.
PANEL_CASES = (Case("A panel hides to a strip, which opens it again", hidden_panel_opens_again),)
