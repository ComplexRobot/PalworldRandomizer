import operator
from collections.abc import Callable

from cases.case import Case
from cases.case_context import CaseContext
from cases.geometry import bottom
from driver.control import Control
from driver.key import Key
from driver.role import Role

# A language of the list that is neither its first nor its last one.
LANGUAGE = "Deutsch"


# Clicks the language button, requires one row below it with the keys and returns that row.
def open_language_list(context: CaseContext) -> Control:
    locators = context.locators()
    button, _ = locators.strip_end(locators.first_row())
    context.actions.click(button.bounds.center)
    row, = context.wait("open the language list", "one row with the keys below the button",
        lambda: context.locators().focused(), lambda rows: len(rows) == 1 and rows[0].role is not Role.TEXT_BOX
            and rows[0].bounds.top >= bottom(button.bounds))
    return row


# Shift+Tab in the open language list moves the keys from the first row to the last, and Tab moves them back. The page
# cancels the own action of the browser, which would move them once more: after Shift+Tab to the row above the last, and
# after Tab out of the list. Leaves the list open.
def language_list_keeps_the_keys(context: CaseContext) -> None:
    first = open_language_list(context)
    context.actions.press_keys(Key.SHIFT, Key.TAB)
    last = _wait_for_other_row(context, "press Shift+Tab", "a row under the first with the keys", first, operator.gt)
    context.actions.press_keys(Key.TAB)
    _wait_for_other_row(context, "press Tab", "a row above the last with the keys", last, operator.lt)


# Waits until one row alone has the keys, which lies in the column of the given one and whose top compares with that of
# the given one as asked, and returns it.
def _wait_for_other_row(context: CaseContext, step: str, expected: str, row: Control,
    compare: Callable[[float, float], bool]) -> Control:
    other, = context.wait(step, expected, lambda: context.locators().focused(), lambda rows: len(rows) == 1
        and rows[0].bounds.left == row.bounds.left and compare(rows[0].bounds.top, row.bounds.top))
    return other


# Clicks LANGUAGE in the open list, and requires the list closed.
def choose_language(context: CaseContext) -> None:
    row, *_ = context.wait("look for the language", f"a row {LANGUAGE!r}", lambda: context.locators().named(LANGUAGE),
        lambda rows: bool(rows))
    context.actions.click(row.bounds.center)
    context.wait(f"click {LANGUAGE!r}", "the list closed", lambda: context.locators().named(LANGUAGE),
        lambda rows: not rows)


# Opens the list, and requires the check mark at LANGUAGE.
def require_language(context: CaseContext) -> None:
    open_language_list(context)
    context.wait("open the language list", f"the check mark at {LANGUAGE!r}",
        lambda: context.locators().is_chosen(LANGUAGE), lambda is_chosen: is_chosen)


# The list keeps the keys, and the language that the user then chooses in it is still chosen after the browser loaded
# the page again.
def chosen_language_survives_a_reload(context: CaseContext) -> None:
    language_list_keeps_the_keys(context)
    choose_language(context)
    context.reload("reload the page")
    require_language(context)


# The case of the language list, the same in every browser. The live tests of the desktop app take its steps apart and
# start the app again in the place of the reload.
LANGUAGE_CASES = (Case("The language list keeps the keys, and a reload the chosen language",
    chosen_language_survives_a_reload),)
