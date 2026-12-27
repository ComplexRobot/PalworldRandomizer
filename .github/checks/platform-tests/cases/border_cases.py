from cases.case import Case
from cases.case_context import CaseContext
from driver.control import Control
from driver.key import Key
from driver.point import Point
from driver.step_failure import StepFailure

# The title of the panel at the left of the Settings page, which also names the border between it and the main part.
PANEL = "Categories"

# How far the case drags the border, and by how much a measured place may then miss the expected one, in pixels.
DISTANCE = 120
ROUNDING = 2


# The user drags the border between the panel and the main part of the Settings page to the right, and it stays there
# after the release, wherever the pointer goes. During a second drag, Escape brings the border back to where it was, and
# it stays there while the button is still held.
def dragging_a_border_changes_the_sizes(context: CaseContext) -> None:
    locators = context.locators()
    _, settings = locators.strip_end(locators.first_row())
    context.actions.click(settings.bounds.center)
    start = context.wait("click the settings button", f"a border beside the panel {PANEL!r}", lambda: _border(context),
        lambda border: border.bounds.width > 0).bounds.center
    end = Point(start.left + DISTANCE, start.top)
    context.actions.press(start)
    context.actions.move(end)
    _wait_border(context, "drag the border to the right", end)
    context.actions.release()
    context.actions.move(start)
    _hold_border(context, "move the pointer back after the release", end)

    context.actions.press(end)
    context.actions.move(start)
    _wait_border(context, "drag the border back", start)
    context.actions.press_keys(Key.ESCAPE)
    _wait_border(context, "press Escape during the drag", end)
    context.actions.move(Point(start.left + DISTANCE / 2, start.top))
    _hold_border(context, "move the pointer after Escape", end)
    context.actions.release()


# The border beside the panel, the narrowest upright control with the name of the panel. Fails the step without one.
def _border(context: CaseContext) -> Control:
    upright = [control for control in context.locators().named(PANEL)
        if control.bounds.width < control.bounds.height]

    if not upright:
        raise StepFailure("find the border", f"an upright control {PANEL!r}", "none")

    return min(upright, key=lambda control: control.bounds.width)


# Waits until the middle of the border is where the point is from left to right.
def _wait_border(context: CaseContext, step: str, point: Point) -> None:
    context.wait(step, f"the border at {point.left}", lambda: _border(context).bounds.center.left,
        lambda left: abs(left - point.left) <= ROUNDING)


# Requires the middle of the border to stay where the point is from left to right.
def _hold_border(context: CaseContext, step: str, point: Point) -> None:
    context.hold(step, f"the border at {point.left}", lambda: _border(context).bounds.center.left,
        lambda left: abs(left - point.left) <= ROUNDING)


# The case of the borders between the parts of a page, the same on every target.
BORDER_CASES = (Case("Dragging a border changes the sizes of its neighbors", dragging_a_border_changes_the_sizes),)
