from cases.case import Case
from cases.case_context import FIRST_TAB, CaseContext
from cases.contents_steps import CONTENTS, PAGE, SELECTED_WORD, TYPED_WORDS, use_new_contents, wait_unchanged

# Among them the names of contents_steps.py that the checks in headless Chromium import from here.
__all__ = ["CONTENTS", "KEPT_CONTENTS_CASE_NAME", "PAGE", "PAGE_CASES", "SELECTED_WORD", "TYPED_WORDS",
    "page_keeps_its_contents_in_another_tab"]

# The name of the case of the contents of a page.
KEPT_CONTENTS_CASE_NAME = "A page keeps its text, selection, scroll position and focus in another tab"


# The page of a tab keeps the typed text, the selected text, the scroll position of a box inside it and the focus while
# the user is in another tab.
def page_keeps_its_contents_in_another_tab(context: CaseContext) -> None:
    contents = context.page_contents("put contents into the page")
    before = use_new_contents(context, contents, PAGE, CONTENTS)
    context.add_tab()
    context.click_tab(FIRST_TAB)
    wait_unchanged(context, contents, "select tab 1 again", before)


# The case of the pages.
PAGE_CASES = (Case(KEPT_CONTENTS_CASE_NAME, page_keeps_its_contents_in_another_tab, needs_page_orders=True),)
