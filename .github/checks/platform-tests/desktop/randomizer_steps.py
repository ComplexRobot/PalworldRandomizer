from cases.case_context import CaseContext
from cases.new_tab_page import RANDOMIZER_PAGE

# The names of the number and of the switch in the first row of ADDITIONAL_SETTINGS, which the tests change.
SEED = "Random Seed: Seed"
SEED_LOCK = "Random Seed: Lock Seed"


# Opens the page from the New Tab page. It shows its first category.
def open_randomizer_page(context: CaseContext) -> None:
    context.click_button("show the New Tab page", RANDOMIZER_PAGE)


# Opens the category of the page.
def open_category(context: CaseContext, category: str) -> None:
    context.click_button(f"look for {category!r}", category)
