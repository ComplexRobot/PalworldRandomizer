from cases.case import Case
from cases.case_context import CaseContext
from cases.geometry import right
from cases.settings_page import CLICK_SETTINGS_BUTTON, open_settings_page
from cases.state_check import StateCheck
from driver.key import Key
from driver.point import Point
from driver.role import Role
from driver.step_failure import StepFailure

# The title of the panel at the left of the Settings page, which also names the border between it and the main part.
PANEL = "Categories"

# The name of the main part of a page, beside which its panels stand.
MAIN_PART = "the main part"

# How far the case drags the border, and by how much a measured place may then miss the expected one, in pixels.
DISTANCE = 120
TOLERANCE = 2

# The name of the case of the border beside a panel.
PANEL_BORDER_CASE_NAME = "Dragging a border changes the sizes of its neighbors"


# The user drags the border between the panel and the main part of the Settings page to the right, and it stays there
# after the release, wherever the pointer goes. The panel is then wider and the main part narrower by as much. During a
# second drag, Escape brings the border back to where it was, and it stays there while the button is still held.
def dragging_a_border_changes_the_sizes(context: CaseContext) -> None:
    open_settings_page(context)
    context.wait(CLICK_SETTINGS_BUTTON, f"a border beside the panel {PANEL!r}",
        lambda: context.locators().border(PANEL), lambda border: border.bounds.width > 0)
    changes = (DISTANCE, -DISTANCE)
    expected = [width + change for width, change in zip(_neighbor_widths(context), changes, strict=False)]

    # Requires that the step left the neighbors of the border in the widths of the first drag.
    def wait_neighbors(step: str) -> None:
        context.wait(step, f"the neighbors of the border {expected} wide", lambda: _neighbor_widths(context),
            lambda widths: all(abs(width - goal) <= TOLERANCE for width, goal in zip(widths, expected, strict=True)))

    drag_border(context, PANEL)
    wait_neighbors("drag the border beside the panel")
    bring_border_back(context, PANEL)
    wait_neighbors("press Escape during a drag of the border beside the panel")


# Drags the border of the name to the right by DISTANCE, and requires that it stays there after the release, wherever
# the pointer goes.
def drag_border(context: CaseContext, name: str) -> None:
    start = context.locators().border(name).bounds.center
    end = Point(start.left + DISTANCE, start.top)
    context.actions.press(start)
    context.actions.move(end)
    require_border(context, name, "drag the border to the right", end, context.wait)
    context.actions.release()
    context.actions.move(start)
    require_border(context, name, "move the pointer back after the release", end, context.hold)


# Drags the border of the name to the left by DISTANCE, and requires that Escape brings it back and that it stays there
# while the button is still held.
def bring_border_back(context: CaseContext, name: str) -> None:
    end = context.locators().border(name).bounds.center
    start = Point(end.left - DISTANCE, end.top)
    context.actions.press(end)
    context.actions.move(start)
    require_border(context, name, "drag the border back", start, context.wait)
    context.actions.press_keys(Key.ESCAPE)
    require_border(context, name, "press Escape during the drag", end, context.wait)
    context.actions.move(Point(start.left + DISTANCE / 2, start.top))
    require_border(context, name, "move the pointer after Escape", end, context.hold)
    context.actions.release()


# The width of the panel that ends at the border and that of the main part that starts there. Fails the step when one of
# them is missing. In WebKit, the width of the panel is the only one.
def _neighbor_widths(context: CaseContext) -> list[float]:
    locators = context.locators()
    border = locators.border(PANEL).bounds
    neighbors = {f"panel {PANEL!r} that ends at the border": [control.bounds.width for control in locators.named(PANEL)
        if control.role is Role.OTHER and abs(right(control.bounds) - border.left) <= TOLERANCE]}

    if not context.profile.runs_webkit:
        neighbors["main part that starts at the border"] = [control.bounds.width
            for control in locators.named(MAIN_PART) if control.role is Role.OTHER
                and abs(control.bounds.left - right(border)) <= TOLERANCE
                and abs(control.bounds.height - border.height) <= TOLERANCE]

    for neighbor, widths in neighbors.items():
        if not widths:
            raise StepFailure("find the neighbors of the border", f"a {neighbor}", f"no {neighbor}")

    return [max(widths) for widths in neighbors.values()]


# Requires, by the check, the middle of the border of the name where the point is from left to right.
def require_border(context: CaseContext, name: str, step: str, point: Point, check: StateCheck[float]) -> None:
    check(step, f"the border at {point.left}", lambda: context.locators().border(name).bounds.center.left,
        lambda left: abs(left - point.left) <= TOLERANCE)


# The case of the borders between the parts of a page, the same on every target.
BORDER_CASES = (Case(PANEL_BORDER_CASE_NAME, dragging_a_border_changes_the_sizes),)
