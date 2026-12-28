from collections.abc import Mapping
from types import MappingProxyType

from cases.case import Case
from cases.case_context import CaseContext
from cases.dropdown import choose_in_dropdown
from cases.focus_steps import go_to
from cases.settings_page import CLICK_SETTINGS_BUTTON, open_settings_page, wait_for_dropdown
from cases.shortcuts import MARK_ALL, TAB_MODIFIERS
from driver.key import Key
from driver.role import Role

# The name of the case.
DATE_CASE_NAME = "A reload keeps the order of dates and drops a bad date format"

# The first choice of the dropdown for the order of dates and of that for the clock, with which the setting follows the
# language of the app. Both dropdowns have it at a first start, and the language is English then.
SAME_AS_LANGUAGE = "Same as language"

# The label of the dropdown for the order of dates on Setup, and an order that a test chooses.
ORDER_LABEL = "Order of day, month and year"
CHOSEN_ORDER = "Day, month, year"

# The label of the dropdown for the separator in dates, the first separator and another one that a test chooses.
SEPARATOR_LABEL = "Separator in dates"
FIRST_SEPARATOR = "Slash (/)"
CHOSEN_SEPARATOR = "Hyphen (-)"

# The label of the dropdown for the clock, and the clock that English does not have, which a test chooses.
CLOCK_LABEL = "Clock"
CHOSEN_CLOCK = "24 hours"

# The time in the examples of a date on the clock of English and on the other one.
FIRST_TIME = "5:08 PM"
CHOSEN_TIME = "17:08"

# The label of the example of a date, and the example in the order of English and in CHOSEN_ORDER. Below them, the
# example in CHOSEN_ORDER with CHOSEN_SEPARATOR, and the one with CHOSEN_CLOCK as well.
EXAMPLE_LABEL = "Example"
EXAMPLES: Mapping[str, str] = MappingProxyType({SAME_AS_LANGUAGE: f"12/31/2026 {FIRST_TIME}",
    CHOSEN_ORDER: f"31/12/2026 {FIRST_TIME}"})
HYPHEN_EXAMPLE = f"31-12-2026 {FIRST_TIME}"
CHOSEN_EXAMPLE = f"31-12-2026 {CHOSEN_TIME}"

# The label of the date format for file names and that of the example of a name, with their texts at a first start.
FORMAT_LABEL = "Date format for file names"
FIRST_FORMAT = "yyyy-MM-dd-HH-mm-ss"
NAME_LABEL = "Example of a file name"
FIRST_NAME = "2026-12-31-17-08-09.csv"

# A date format that Windows allows in no file name, and the message of its warning.
BAD_FORMAT = "HH:mm"
WARNING = "Not every system allows the character : in a file name. Use another one, such as a hyphen."

# More presses of the Tab key than lead from the start of the Settings page to any text box of Setup.
MOST_PRESSES = 40


# Opens Setup and chooses CHOSEN_ORDER, CHOSEN_SEPARATOR and CHOSEN_CLOCK, from the top of the page to its bottom. The
# example of a date shows each choice at once.
def choose_date_form(context: CaseContext) -> None:
    open_settings_page(context)
    wait_for_dropdown(context, CLICK_SETTINGS_BUTTON, ORDER_LABEL, SAME_AS_LANGUAGE)
    _wait_for_text(context, "open Setup", EXAMPLE_LABEL, EXAMPLES[SAME_AS_LANGUAGE])
    _choose(context, ORDER_LABEL, CHOSEN_ORDER, EXAMPLES[CHOSEN_ORDER])
    _choose(context, SEPARATOR_LABEL, CHOSEN_SEPARATOR, HYPHEN_EXAMPLE)
    _choose(context, CLOCK_LABEL, CHOSEN_CLOCK, CHOSEN_EXAMPLE)


# Types BAD_FORMAT in the place of the date format on Setup and presses Enter, at which a good one counts. Requires its
# warning, and that the format before stays in use, which the example of a name shows.
def type_bad_format(context: CaseContext) -> None:
    step = f"type {BAD_FORMAT!r} and press Enter"
    _go_to_text_box(context, FORMAT_LABEL)
    _wait_for_text(context, "go to the date format", FORMAT_LABEL, FIRST_FORMAT)
    context.actions.press_keys(TAB_MODIFIERS[context.profile.operating_system], MARK_ALL)
    context.actions.type_text(BAD_FORMAT)
    _wait_for_text(context, f"type {BAD_FORMAT!r}", FORMAT_LABEL, BAD_FORMAT)
    context.actions.press_keys(Key.ENTER)
    context.wait_button(step, WARNING)
    _wait_for_text(context, step, NAME_LABEL, FIRST_NAME)


# Opens Setup in an app that started again, and requires the choices of choose_date_form with their example and the last
# good date format.
def require_date_form(context: CaseContext) -> None:
    step = "open Setup again"
    open_settings_page(context)
    wait_for_dropdown(context, CLICK_SETTINGS_BUTTON, ORDER_LABEL, CHOSEN_ORDER)
    context.wait(step, f"the separator {CHOSEN_SEPARATOR!r} and the clock {CHOSEN_CLOCK!r}",
        lambda: tuple(context.locators().dropdown(label).value for label in (SEPARATOR_LABEL, CLOCK_LABEL)),
        lambda values: values == (CHOSEN_SEPARATOR, CHOSEN_CLOCK))
    _wait_for_text(context, step, EXAMPLE_LABEL, CHOSEN_EXAMPLE)
    _wait_for_text(context, step, FORMAT_LABEL, FIRST_FORMAT)


# Has the clock follow the language again, in the open Setup with the choices of choose_date_form. The example of a date
# shows this at once and keeps the chosen order and separator.
def return_to_the_clock_of_the_language(context: CaseContext) -> None:
    _choose(context, CLOCK_LABEL, SAME_AS_LANGUAGE, HYPHEN_EXAMPLE)


# The user chooses an order, a separator and a clock for dates, each of which changes the example, and types a date
# format that is not good, which gets a warning. The three are still chosen after the browser loaded the page again, and
# the format is not. In the end the clock follows the language again.
def chosen_date_form_survives_a_reload(context: CaseContext) -> None:
    choose_date_form(context)
    type_bad_format(context)
    context.reload()
    require_date_form(context)
    return_to_the_clock_of_the_language(context)


# Chooses the choice in the dropdown with the label, and requires that the example of a date changes to the text.
def _choose(context: CaseContext, label: str, choice: str, example: str) -> None:
    choose_in_dropdown(context, label, choice)
    _wait_for_text(context, f"choose {choice!r}", EXAMPLE_LABEL, example)


# Requires that the step left the text box with the label holding the text.
def _wait_for_text(context: CaseContext, step: str, label: str, text: str) -> None:
    context.wait(step, f"the text box {label!r} with {text!r}", lambda: context.locators().text_box(label).value,
        lambda value: value == text)


# Presses the Tab key until the text box with the label has the keys, for which the browser scrolls to it. Safari goes
# from text box to text box, and the other browsers from control to control.
def _go_to_text_box(context: CaseContext, label: str) -> None:
    go_to(context, (Key.TAB,), f"the text box {label!r}",
        lambda control: (control.role, control.name) == (Role.TEXT_BOX, label), MOST_PRESSES)


# The case of the dates, the same in every browser. The live tests of the desktop app take its steps apart and start
# the app again in the place of the reload.
DATE_CASES = (
    Case(DATE_CASE_NAME, chosen_date_form_survives_a_reload),
)
