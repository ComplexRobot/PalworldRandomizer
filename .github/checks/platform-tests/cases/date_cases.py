from cases.case import Case
from cases.case_context import CaseContext
from cases.dropdown import choose_in_dropdown
from cases.settings_page import open_settings_page
from cases.shortcuts import TAB_MODIFIERS
from driver.key import Key
from driver.role import Role
from driver.step_failure import StepFailure

# The label of the dropdown for the order of dates on Setup, the order of English, in which the app starts, and another
# one that a test chooses.
ORDER_LABEL = "Order of day, month and year"
FIRST_ORDER = "Month, day, year"
CHOSEN_ORDER = "Day, month, year"

# The label of the example of a date, and the example in each of the two orders.
EXAMPLE_LABEL = "Example"
EXAMPLES = {FIRST_ORDER: "12/31/2026 5:08 PM", CHOSEN_ORDER: "31/12/2026 5:08 PM"}

# The label of the date format for file names and that of the example of a name, with their texts at a first start.
FORMAT_LABEL = "Date format for file names"
FIRST_FORMAT = "MM-dd-yy-HH-mm-ss"
NAME_LABEL = "Example of a file name"
FIRST_NAME = "12-31-26-17-08-09.csv"

# A date format that Windows allows in no file name, and the message of its warning.
BAD_FORMAT = "HH:mm"
WARNING = "Not every system allows the character : in a file name. Use another one, such as a hyphen."

# The key that marks the whole text of a text box, beside the modifier of the tabs.
MARK_ALL = "a"

# More presses of the Tab key than lead from the start of the Settings page to any text box of Setup.
MOST_PRESSES = 40


# Opens Setup and chooses CHOSEN_ORDER, which the example of a date shows at once.
def choose_date_order(context: CaseContext) -> None:
    open_settings_page(context)
    _wait_for_order(context, FIRST_ORDER)
    _wait_for_text(context, "open Setup", EXAMPLE_LABEL, EXAMPLES[FIRST_ORDER])
    choose_in_dropdown(context, ORDER_LABEL, CHOSEN_ORDER)
    _wait_for_text(context, f"choose {CHOSEN_ORDER!r}", EXAMPLE_LABEL, EXAMPLES[CHOSEN_ORDER])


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
    context.wait(step, f"a button {WARNING!r}", lambda: context.locators().named(WARNING),
        lambda found: [control.role for control in found if control.role is Role.BUTTON] == [Role.BUTTON])
    _wait_for_text(context, step, NAME_LABEL, FIRST_NAME)


# Opens Setup in an app that started again, and requires CHOSEN_ORDER with its example and the last good date format.
def require_date_order(context: CaseContext) -> None:
    open_settings_page(context)
    _wait_for_order(context, CHOSEN_ORDER)
    _wait_for_text(context, "open Setup again", EXAMPLE_LABEL, EXAMPLES[CHOSEN_ORDER])
    _wait_for_text(context, "open Setup again", FORMAT_LABEL, FIRST_FORMAT)


# The user chooses an order of dates, which changes the example, and types a date format that is not good, which gets a
# warning. The order is still chosen after the browser loaded the page again, and the format is not.
def chosen_date_order_survives_a_reload(context: CaseContext) -> None:
    choose_date_order(context)
    type_bad_format(context)
    context.reload("reload the page")
    require_date_order(context)


# Requires the dropdown for the order of dates with the order in it.
def _wait_for_order(context: CaseContext, order: str) -> None:
    context.wait("click the settings button", f"the dropdown {ORDER_LABEL!r} with {order!r}",
        lambda: context.locators().dropdown(ORDER_LABEL).value, lambda value: value == order)


# Requires that the step left the text box with the label holding the text.
def _wait_for_text(context: CaseContext, step: str, label: str, text: str) -> None:
    context.wait(step, f"the text box {label!r} with {text!r}", lambda: context.locators().text_box(label).value,
        lambda value: value == text)


# Presses the Tab key until the text box with the label has the keys, for which the browser scrolls to it. Safari goes
# from text box to text box, and the other browsers from control to control.
def _go_to_text_box(context: CaseContext, label: str) -> None:
    for _ in range(MOST_PRESSES):
        before = context.locators().focused()

        if [(control.role, control.name) for control in before] == [(Role.TEXT_BOX, label)]:
            return

        context.actions.press_keys(Key.TAB)
        context.wait("press Tab", "the keys on another control", lambda: context.locators().focused(),
            lambda focused: bool(focused) and focused != before)

    raise StepFailure("press Tab", f"the keys in the text box {label!r}", f"{MOST_PRESSES} presses without it")


# The case of the dates, the same in every browser. The live tests of the desktop app take its steps apart and start
# the app again in the place of the reload.
DATE_CASES = (
    Case("A reload keeps the order of dates and drops a bad date format", chosen_date_order_survives_a_reload),
)
