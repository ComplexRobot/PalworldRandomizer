from cases.case_context import CaseContext


# Clicks the settings button, which shows the Settings page, with Setup as its first category.
def open_settings_page(context: CaseContext) -> None:
    locators = context.locators()
    _, settings_button = locators.strip_end(locators.first_row())
    context.actions.click(settings_button.bounds.center)
