import operator
from collections.abc import Callable

from cases.case import Case
from cases.case_context import CaseContext
from cases.dropdown import choose_in_dropdown
from cases.geometry import bottom
from driver.control import Control
from driver.key import Key
from driver.role import Role

# A language of the list that is neither its first nor its last one.
LANGUAGE = "Deutsch"

# The label of the dropdown on the Settings page.
LANGUAGE_LABEL = "Language"

# The first language of the list, which the app has at a first start.
FIRST_LANGUAGE = "English"

# The roles of the controls of a page that can have the keys before the list opens.
PAGE_ROLES = (Role.TEXT_BOX, Role.COMBO_BOX)


# Clicks the language button, requires one row below it with the keys and returns that row.
def open_language_list(context: CaseContext) -> Control:
    locators = context.locators()
    button, _ = locators.strip_end(locators.first_row())
    context.actions.click(button.bounds.center)
    row, = context.wait("open the language list", "one row with the keys below the button",
        lambda: context.locators().focused(), lambda rows: len(rows) == 1 and rows[0].role not in PAGE_ROLES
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


# Clicks the language in the open list, and requires the list closed.
def choose_language(context: CaseContext, language: str = LANGUAGE) -> None:
    row, *_ = context.wait("look for the language", f"a row {language!r}", lambda: context.locators().named(language),
        lambda rows: bool(rows))
    context.actions.click(row.bounds.center)
    context.wait(f"click {language!r}", "the list closed", lambda: context.locators().named(language),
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


# The dropdown of the language on the Settings page and the list of the language button always show the same language.
# The user chooses LANGUAGE in the dropdown and FIRST_LANGUAGE in the list, so that a later start has the first one
# again.
def dropdown_and_button_show_the_same_language(context: CaseContext) -> None:
    locators = context.locators()
    _, settings_button = locators.strip_end(locators.first_row())
    context.actions.click(settings_button.bounds.center)
    _wait_for_dropdown(context, "click the settings button", FIRST_LANGUAGE)
    choose_in_dropdown(context, LANGUAGE_LABEL, LANGUAGE)
    require_language(context)
    choose_language(context, FIRST_LANGUAGE)
    _wait_for_dropdown(context, f"choose {FIRST_LANGUAGE!r} in the language list", FIRST_LANGUAGE)


# Requires the dropdown of the language with the language in it.
def _wait_for_dropdown(context: CaseContext, step: str, language: str) -> None:
    context.wait(step, f"the dropdown {LANGUAGE_LABEL!r} with {language!r}",
        lambda: context.locators().dropdown(LANGUAGE_LABEL).value, lambda value: value == language)


# The cases of the language, the same in every browser. The live tests of the desktop app take the steps of the first
# one apart and start the app again in the place of the reload.
LANGUAGE_CASES = (
    Case("The language list keeps the keys, and a reload the chosen language", chosen_language_survives_a_reload),
    Case("The dropdown and the language button show the same language", dropdown_and_button_show_the_same_language),
)
