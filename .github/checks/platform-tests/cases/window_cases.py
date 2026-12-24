from cases.case import Case
from cases.case_context import CaseContext
from cases.geometry import bottom
from cases.strip_view import StripView
from cases.target_profile import TargetProfile
from cases.window_button import WindowButton
from driver.step_failure import StepFailure

# The most tabs a case adds to make the strip wrap into a second row.
WRAP_LIMIT = 40


# No tab, button or text box of the app overlaps a window button, with one tab and with the tabs in two rows.
def strip_leaves_the_window_buttons_clear(context: CaseContext) -> None:
    for button in WindowButton:
        context.locators().window_button(button)

    _wait_clear(context, "read the strip with one tab")

    for _ in range(WRAP_LIMIT):
        if _wrapped(context.strip()):
            break

        context.add_tab()
    else:
        raise StepFailure("add tabs until the strip wraps", f"a second row within {WRAP_LIMIT} tabs",
            f"{context.strip()!r}")

    _wait_clear(context, "read the strip with the tabs in two rows")


# The browser build draws no window button: the browser's own window has them.
def browser_shows_no_window_buttons(context: CaseContext) -> None:
    context.strip()
    buttons = context.locators().window_buttons()

    if buttons:
        raise StepFailure("read the app's controls", "no window button in the page",
            ", ".join(button.value for button in buttons))


# Requires every window button clear of the app's tabs, buttons and text boxes.
def _wait_clear(context: CaseContext, step: str) -> None:
    context.wait(step, "no tab, button or text box over a window button",
        lambda: context.locators().window_button_overlaps(), lambda overlaps: not overlaps)


# Whether an entry of the strip lies below the first tab, in a second row.
def _wrapped(strip: StripView) -> bool:
    first_row_bottom = bottom(strip.tab(0).bounds)
    return any(entry.bounds.top >= first_row_bottom for entry in strip.entries)


# The window case of the target: in the desktop app that the strip leaves the window buttons clear, whose other window
# tests are the live ones, and in a browser that the page draws no window button.
def window_cases(profile: TargetProfile) -> tuple[Case, ...]:
    if profile.is_desktop:
        return (Case("The strip leaves the window buttons clear", strip_leaves_the_window_buttons_clear),)

    return (Case("A browser page shows no window buttons", browser_shows_no_window_buttons),)
