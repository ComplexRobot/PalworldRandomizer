from cases.case_context import CaseContext
from cases.new_tab_page import FOUND_PAGE, SEARCH

# The step that opens the page with the panel.
CLICK_PAGE_BUTTON = "click the page button"


# Opens FOUND_PAGE, which has the panel FOUND_PANEL, from the New Tab page by its button.
def open_page_with_a_panel(context: CaseContext) -> None:
    context.type_in_search(SEARCH)
    context.actions.click(context.wait_button(f"type {SEARCH!r}", FOUND_PAGE).bounds.center)
