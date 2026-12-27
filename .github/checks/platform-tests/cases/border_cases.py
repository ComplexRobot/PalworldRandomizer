from cases.case import Case
from cases.case_context import CaseContext
from cases.geometry import right
from driver.control import Control
from driver.key import Key
from driver.point import Point
from driver.role import Role
from driver.step_failure import StepFailure

# The title of the panel at the left of the Settings page, which also names the border between it and the main part.
PANEL = "Categories"

# How far the case drags the border, and by how much a measured place may then miss the expected one, in pixels.
DISTANCE = 120
ROUNDING = 2


# The user drags the border between the panel and the main part of the Settings page to the right, and it stays there
# after the release, wherever the pointer goes. The panel is then wider and the main part narrower by as much. During a
# second drag, Escape brings the border back to where it was, and it stays there while the button is still held.
def dragging_a_border_changes_the_sizes(context: CaseContext) -> None:
    locators = context.locators()
    _, settings = locators.strip_end(locators.first_row())
    context.actions.click(settings.bounds.center)
    context.wait("click the settings button", f"a border beside the panel {PANEL!r}",
        lambda: border_named(context, PANEL), lambda border: border.bounds.width > 0)
    changes = (DISTANCE, -DISTANCE)
    expected = [width + change for width, change in zip(_neighbor_widths(context), changes, strict=False)]

    # Requires that the step left the neighbors of the border in the widths of the first drag.
    def wait_neighbors(step: str) -> None:
        context.wait(step, f"the neighbors of the border {expected} wide", lambda: _neighbor_widths(context),
            lambda widths: all(abs(width - goal) <= ROUNDING for width, goal in zip(widths, expected, strict=True)))

    drag_border(context, PANEL)
    wait_neighbors("drag the border beside the panel")
    bring_border_back(context, PANEL)
    wait_neighbors("press Escape during a drag of the border beside the panel")


# Drags the border of the name to the right by DISTANCE, and requires that it stays there after the release, wherever
# the pointer goes.
def drag_border(context: CaseContext, name: str) -> None:
    start = border_named(context, name).bounds.center
    end = Point(start.left + DISTANCE, start.top)
    context.actions.press(start)
    context.actions.move(end)
    wait_border(context, name, "drag the border to the right", end)
    context.actions.release()
    context.actions.move(start)
    _hold_border(context, name, "move the pointer back after the release", end)


# Drags the border of the name to the left by DISTANCE, and requires that Escape brings it back and that it stays there
# while the button is still held.
def bring_border_back(context: CaseContext, name: str) -> None:
    end = border_named(context, name).bounds.center
    start = Point(end.left - DISTANCE, end.top)
    context.actions.press(end)
    context.actions.move(start)
    wait_border(context, name, "drag the border back", start)
    context.actions.press_keys(Key.ESCAPE)
    wait_border(context, name, "press Escape during the drag", end)
    context.actions.move(Point(start.left + DISTANCE / 2, start.top))
    _hold_border(context, name, "move the pointer after Escape", end)
    context.actions.release()


# The width of the panel that ends at the border and that of the main part that starts there, each 0 when no control of
# this kind does. WebKit lists no control for the main part, so the width of the panel is then the only one.
def _neighbor_widths(context: CaseContext) -> list[float]:
    border = border_named(context, PANEL).bounds
    locators = context.locators()
    panel = [control.bounds.width for control in locators.named(PANEL)
        if control.role is Role.OTHER and abs(right(control.bounds) - border.left) <= ROUNDING]
    main = [control.bounds.width for control in locators.named("")
        if control.role is Role.OTHER and abs(control.bounds.left - right(border)) <= ROUNDING
            and abs(control.bounds.height - border.height) <= ROUNDING]
    return [max(widths, default=0) for widths in ((panel,) if context.profile.runs_webkit else (panel, main))]


# The border of the name. Fails the step unless exactly one separator has it.
def border_named(context: CaseContext, name: str) -> Control:
    borders = [control for control in context.locators().named(name) if control.role is Role.SEPARATOR]

    if len(borders) != 1:
        raise StepFailure("find the border", f"exactly one border {name!r}", f"{len(borders)}")

    return borders[0]


# Waits until the middle of the border of the name is where the point is from left to right.
def wait_border(context: CaseContext, name: str, step: str, point: Point) -> None:
    context.wait(step, f"the border at {point.left}", lambda: border_named(context, name).bounds.center.left,
        lambda left: abs(left - point.left) <= ROUNDING)


# Requires the middle of the border of the name to stay where the point is from left to right.
def _hold_border(context: CaseContext, name: str, step: str, point: Point) -> None:
    context.hold(step, f"the border at {point.left}", lambda: border_named(context, name).bounds.center.left,
        lambda left: abs(left - point.left) <= ROUNDING)


# The case of the borders between the parts of a page, the same on every target.
BORDER_CASES = (Case("Dragging a border changes the sizes of its neighbors", dragging_a_border_changes_the_sizes),)
