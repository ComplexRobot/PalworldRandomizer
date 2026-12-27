from cases.case_context import CaseContext
from driver.key import Key


# Chooses the choice in the dropdown with the label, as a user does: opens the dropdown by a click, presses the first
# letter of the choice, with which no other choice begins, and then Enter. Requires that the click alone changes
# nothing, which also gives each system the time to open the choices.
def choose_in_dropdown(context: CaseContext, label: str, choice: str) -> None:
    dropdown = context.locators().dropdown(label)
    context.actions.click(dropdown.bounds.center)
    context.hold(f"click the dropdown {label!r}", f"{dropdown.value!r} still chosen",
        lambda: context.locators().dropdown(label).value, lambda value: value == dropdown.value)
    context.actions.press_keys(choice[0].lower())
    context.actions.press_keys(Key.ENTER)
    context.wait(f"choose {choice!r} in the dropdown", f"the dropdown {label!r} with {choice!r}",
        lambda: context.locators().dropdown(label).value, lambda value: value == choice)
