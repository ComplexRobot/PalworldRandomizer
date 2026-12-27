from cases.case_context import CaseContext
from cases.new_tab_page import FOUND_PAGE, SEARCH
from driver.control import Control
from driver.role import Role


# Opens FOUND_PAGE, which has the panel FOUND_PANEL, from the New Tab page by its button.
def open_page_with_a_panel(context: CaseContext) -> None:
    context.type_in_search(SEARCH)
    page_button, = context.wait(f"type {SEARCH!r}", f"a button {FOUND_PAGE!r}",
        lambda: buttons_named(context, FOUND_PAGE), lambda buttons: len(buttons) == 1)
    context.actions.click(page_button.bounds.center)


# The buttons that have one of the names.
def buttons_named(context: CaseContext, *names: str) -> list[Control]:
    locators = context.locators()
    return [control for name in names for control in locators.named(name) if control.role is Role.BUTTON]
