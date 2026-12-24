from cases.browser import Browser
from cases.case import Case
from cases.case_context import CaseContext
from cases.geometry import bottom, right
from cases.strip_view import StripView
from cases.target_profile import TargetProfile
from cases.window_button import WindowButton
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure

# The most tabs a case adds to make the strip wrap into a second row.
WRAP_LIMIT = 40

# The names of the buttons at the end of the tab strip in their order, the space between the last one and the end of the
# first row, and how far a measured place may lie from the expected one.
STRIP_END_NAMES = ("Language", "Settings")
STRIP_END_SPACE = 8
TOLERANCE = 1


# No tab, button or text box of the app overlaps a window button, with one tab and with the tabs in two rows.
def strip_leaves_the_window_buttons_clear(context: CaseContext) -> None:
    for button in WindowButton:
        context.locators().window_button(button)

    _wait_clear(context, "read the strip with one tab")
    _wrap_tabs(context)
    _wait_clear(context, "read the strip with the tabs in two rows")


# The tabs wrap into a second row, and the first row still ends with the language button and the settings button.
def wrapped_tabs_leave_the_end_of_the_first_row(context: CaseContext) -> None:
    _wrap_tabs(context)
    first_row_ends_with_the_buttons(context, "read the strip with the tabs in two rows", context.locators().first_row())


# Requires the language button and the settings button side by side in the row, in this order and right of the entries
# of the strip in it, with STRIP_END_SPACE between the settings button and the right end of the row.
def first_row_ends_with_the_buttons(context: CaseContext, step: str, row: Rectangle) -> None:
    context.wait(step, "the first row ending with the language button and the settings button",
        lambda: _strip_end_breaks(context, row), lambda breaks: not breaks)


# What the end of the row breaks of first_row_ends_with_the_buttons, each with the places read.
def _strip_end_breaks(context: CaseContext, row: Rectangle) -> list[str]:
    locators = context.locators()
    buttons = locators.strip_end(row)
    language, settings = (button.bounds for button in buttons)
    entries_end = max(right(entry.bounds) for entry in locators.strip().entries if entry.bounds.top < bottom(row))
    names = tuple(button.name for button in buttons)
    space = right(row) - right(settings)
    rules = {
        f"the buttons are named {names}": names == STRIP_END_NAMES,
        f"the entries end at {entries_end}, the language button is at {language}": entries_end < language.left,
        f"the settings button is at {settings}, the language button at {language}": right(language) <= settings.left,
        f"the settings button ends {space} before the row": abs(space - STRIP_END_SPACE) <= TOLERANCE,
        f"the buttons at {language} and {settings} leave the row {row}": all(
            row.top <= bounds.top and bottom(bounds) <= bottom(row) for bounds in (language, settings)),
    }
    return [broken for broken, holds in rules.items() if not holds]


# Adds tabs until an entry of the strip lies in a second row.
def _wrap_tabs(context: CaseContext) -> None:
    for _ in range(WRAP_LIMIT):
        if _wrapped(context.strip()):
            break

        context.add_tab()
    else:
        raise StepFailure("add tabs until the strip wraps", f"a second row within {WRAP_LIMIT} tabs",
            f"{context.strip()!r}")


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


# The window cases of the target: in the desktop app that the strip leaves the window buttons clear, whose other window
# tests are the live ones, and in a browser that the page draws no window button. Firefox runs in no desktop app, so its
# layout of wrapped tabs has a case of its own.
def window_cases(profile: TargetProfile) -> tuple[Case, ...]:
    if profile.is_desktop:
        return (Case("The strip leaves the window buttons clear", strip_leaves_the_window_buttons_clear),)

    no_buttons = Case("A browser page shows no window buttons", browser_shows_no_window_buttons)

    if profile.browser is not Browser.FIREFOX:
        return (no_buttons,)

    return no_buttons, Case("Wrapped tabs leave the language and the settings button at the end of the first row",
        wrapped_tabs_leave_the_end_of_the_first_row)
