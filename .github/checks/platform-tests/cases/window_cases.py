from cases.case import Case
from cases.case_context import CaseContext
from cases.geometry import bottom, right
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import shortcut_for
from cases.strip_view import StripView
from cases.target_profile import TargetProfile
from cases.window_button import WindowButton
from driver.point import Point
from driver.rectangle import Rectangle
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.window_state import WindowState

# How far a case drags the window by its strip, across and down.
MOVE_OFFSET = Point(60, 40)

# How far a case drags the window's bottom right corner outward, across and down.
RESIZE_OFFSET = Point(40, 30)

# How far inside the window's bounds a case presses to take its bottom right corner.
RESIZE_GRIP_INSET = 2

# How far a measured place or size may lie from the expected one, for the system's rounding.
TOLERANCE = 1.0

# The most tabs a case adds to make the strip wrap into a second row.
WRAP_LIMIT = 40


# The Close button ends the app with no uncaught error, which is the only case that expects the app to exit.
def close_ends_the_app(context: CaseContext) -> None:
    _wait_normal(context, "start the app")
    context.actions.click(context.locators().window_button(WindowButton.CLOSE).bounds.center)
    context.expect_clean_exit(f"click {WindowButton.CLOSE.value}")


# Maximize, the same button again and Minimize maximize, restore and minimize the window. Minimize is last, since no
# driver call brings a minimized window back.
def window_buttons_work(context: CaseContext) -> None:
    _wait_normal(context, "start the app")
    _click_window_button(context, WindowButton.MAXIMIZE, ShowState.MAXIMIZED)
    _click_window_button(context, WindowButton.MAXIMIZE, ShowState.NORMAL)
    _click_window_button(context, WindowButton.MINIMIZE, ShowState.MINIMIZED)


# No tab, button or text box of the app overlaps a window button, with one tab and with the tabs in two rows.
def strip_leaves_the_window_buttons_clear(context: CaseContext) -> None:
    for button in WindowButton:
        context.locators().window_button(button)

    _wait_clear(context, "read the strip with one tab")

    for _ in range(WRAP_LIMIT):
        if _wrapped(context.strip()):
            break

        context.click_plus()
    else:
        raise StepFailure("add tabs until the strip wraps", f"a second row within {WRAP_LIMIT} tabs",
            f"{context.strip()!r}")

    _wait_clear(context, "read the strip with the tabs in two rows")


# A drag on empty strip space moves the window by the drag's offset and keeps its size.
def dragging_the_strip_moves_the_window(context: CaseContext) -> None:
    before = _wait_normal(context, "start the app").bounds
    _drag(context, context.locators().empty_strip_point(), MOVE_OFFSET)
    expected = Rectangle(before.left + MOVE_OFFSET.left, before.top + MOVE_OFFSET.top, before.width, before.height)
    context.wait("drag empty strip space", f"the window at {expected}", context.window,
        lambda window: _near(window.bounds, expected))


# A drag of the window's bottom right corner outward makes the window wider and taller by the drag's offset.
def dragging_the_corner_resizes_the_window(context: CaseContext) -> None:
    before = _wait_normal(context, "start the app").bounds
    grip = Point(right(before) - RESIZE_GRIP_INSET, bottom(before) - RESIZE_GRIP_INSET)
    _drag(context, grip, RESIZE_OFFSET)
    width = before.width + RESIZE_OFFSET.left
    height = before.height + RESIZE_OFFSET.top
    context.wait("drag the bottom right corner", f"the window {width}x{height} or larger", context.window,
        lambda window: window.bounds.width >= width - TOLERANCE and window.bounds.height >= height - TOLERANCE)


# A double-click on empty strip space maximizes the window, which stays maximized until a second one restores it. A
# double-click on a tab or on the app icon then leaves the window as it is.
def double_click_on_the_strip_maximizes_and_restores(context: CaseContext) -> None:
    _wait_normal(context, "start the app")
    _double_click_empty_space(context, ShowState.MAXIMIZED)
    _double_click_empty_space(context, ShowState.NORMAL)

    for name, point in (("a tab", context.strip().tab(0).bounds.center),
        ("the app icon", context.locators().app_icon().bounds.center)):
        context.actions.click(point, count=2)
        context.hold(f"double-click {name}", "the window normal", context.window,
            lambda window: window.show_state == ShowState.NORMAL)


# Keys reach the app after a click on a window button: the new tab shortcut adds a tab with no click into the app.
def keys_reach_the_app_after_a_window_button(context: CaseContext) -> None:
    _wait_normal(context, "start the app")
    _click_window_button(context, WindowButton.MAXIMIZE, ShowState.MAXIMIZED)
    new_tab = shortcut_for(context.profile.operating_system, ShortcutAction.NEW_TAB)
    count = len(context.strip().tabs)
    context.actions.press_keys(*new_tab.chord)
    context.settle(f"press {new_tab.text}", f"{count + 1} tabs", context.strip,
        lambda strip: len(strip.tabs) == count + 1)


# The browser build draws no window button: the browser's own window has them.
def browser_shows_no_window_buttons(context: CaseContext) -> None:
    context.strip()
    buttons = context.locators().window_buttons()

    if buttons:
        raise StepFailure("read the app's controls", "no window button in the page",
            ", ".join(button.value for button in buttons))


# Clicks the window button and requires the window to come to the state and stay there.
def _click_window_button(context: CaseContext, button: WindowButton, state: ShowState) -> None:
    context.actions.click(context.locators().window_button(button).bounds.center)
    context.settle(f"click {button.value}", f"the window {state.value}", context.window,
        lambda window: window.show_state == state)


# Double-clicks empty strip space and requires the window to come to the state and stay there.
def _double_click_empty_space(context: CaseContext, state: ShowState) -> None:
    context.actions.click(context.locators().empty_strip_point(), count=2)
    context.settle("double-click empty strip space", f"the window {state.value}", context.window,
        lambda window: window.show_state == state)


# Waits for the window shown normal and returns its state.
def _wait_normal(context: CaseContext, step: str) -> WindowState:
    return context.wait(step, "the window normal", context.window,
        lambda window: window.show_state == ShowState.NORMAL)


# Presses the left button at the start, moves by the offset in two steps and releases there.
def _drag(context: CaseContext, start: Point, offset: Point) -> None:
    context.actions.press(start)
    context.actions.move(Point(start.left + offset.left / 2, start.top + offset.top / 2))
    context.actions.move(Point(start.left + offset.left, start.top + offset.top))
    context.actions.release()


# Requires every window button clear of the app's tabs, buttons and text boxes.
def _wait_clear(context: CaseContext, step: str) -> None:
    context.wait(step, "no tab, button or text box over a window button",
        lambda: context.locators().window_button_overlaps(), lambda overlaps: not overlaps)


# Whether an entry of the strip lies below the first tab, in a second row.
def _wrapped(strip: StripView) -> bool:
    first_row_bottom = bottom(strip.tab(0).bounds)
    return any(entry.bounds.top >= first_row_bottom for entry in strip.entries)


# Whether the two areas match within TOLERANCE.
def _near(measured: Rectangle, expected: Rectangle) -> bool:
    return all(abs(first - second) <= TOLERANCE for first, second in ((measured.left, expected.left),
        (measured.top, expected.top), (measured.width, expected.width), (measured.height, expected.height)))


# The window cases of the target: the window's buttons, clearance, move, resize, double-click and focus in the
# desktop app, and in a browser only that the page draws no window button.
def window_cases(profile: TargetProfile) -> tuple[Case, ...]:
    if not profile.is_desktop:
        return (Case("A browser page shows no window buttons", browser_shows_no_window_buttons),)

    return (
        Case("The window buttons maximize, restore and minimize", window_buttons_work),
        Case("The strip leaves the window buttons clear", strip_leaves_the_window_buttons_clear),
        Case("Dragging the strip moves the window", dragging_the_strip_moves_the_window),
        Case("Dragging the corner resizes the window", dragging_the_corner_resizes_the_window),
        Case("A double-click on empty strip space maximizes and restores",
            double_click_on_the_strip_maximizes_and_restores),
        Case("Keys reach the app after a click on a window button", keys_reach_the_app_after_a_window_button),
        Case("The Close button ends the app with no error", close_ends_the_app),
    )
