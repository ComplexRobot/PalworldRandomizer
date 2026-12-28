from cases.case_context import CaseContext

# The step of open_settings_page.
CLICK_SETTINGS_BUTTON = "click the settings button"


# Clicks the settings button, which shows the Settings page, with Setup as its first category.
def open_settings_page(context: CaseContext) -> None:
    context.actions.click(context.locators().settings_button().bounds.center)


# Requires that the step left the dropdown with the label showing the choice.
def wait_for_dropdown(context: CaseContext, step: str, label: str, choice: str) -> None:
    context.wait(step, f"the dropdown {label!r} with {choice!r}", lambda: context.locators().dropdown(label).value,
        lambda value: value == choice)
