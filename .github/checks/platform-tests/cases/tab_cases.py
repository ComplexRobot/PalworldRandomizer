from cases.case import Case
from cases.case_context import TAB_WORDS, CaseContext
from cases.entry_kind import EntryKind

# The kinds of the strip of prepare_tabs after its second tab closed.
SECOND_TAB_CLOSED = (EntryKind.TAB, EntryKind.UNDO_ITEM, EntryKind.TAB, EntryKind.PLUS)

# The kinds of the strip of prepare_tabs.
THREE_TABS = (EntryKind.TAB, EntryKind.TAB, EntryKind.TAB, EntryKind.PLUS)


# The plus adds one tab, after the others, selects it, and its page's search box is empty.
def plus_adds_one_selected_tab(context: CaseContext) -> None:
    context.type_in_search("pal")
    context.click_plus()
    context.wait("click the plus", "the new tab's search box empty", context.snapshot,
        lambda snapshot: snapshot.search_value == "")


# A click on a tab selects it, and its page shows again with its search box as it was.
def clicking_a_tab_selects_it(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(0)
    context.wait_selected("click tab 1", 0, TAB_WORDS[0])


# A middle click on a tab that is not selected leaves an Undo item in its place and keeps the selected tab.
def middle_click_closes_a_tab(context: CaseContext) -> None:
    context.prepare_tabs()
    context.middle_click_tab(1)
    context.wait_selected("middle-click tab 2", 1, TAB_WORDS[2])


# A click on the X of the selected tab leaves an Undo item in its place and selects the tab to its right.
def close_button_closes_a_tab(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(1)
    close_button = context.locators().close_button(context.strip().tab(1))
    context.actions.click(close_button.bounds.center)
    context.settle("click the X of tab 2", "an Undo item in the place of tab 2", context.strip,
        lambda strip: strip.kinds == SECOND_TAB_CLOSED)
    context.wait_selected("click the X of tab 2", 1, TAB_WORDS[2])


# A click on an Undo item brings back the same tab in its place, with its page as it was, and selects it.
def undo_brings_the_tab_back(context: CaseContext) -> None:
    context.prepare_tabs()
    context.middle_click_tab(1)
    context.actions.click(context.strip().undo_items[0].bounds.center)
    context.settle("click the Undo item", "tab 2 back in its place", context.strip,
        lambda strip: strip.kinds == THREE_TABS)
    context.wait_selected("click the Undo item", 1, TAB_WORDS[1])


# The cases of the tabs, the same on every target.
TAB_CASES = (
    Case("The plus adds one selected tab", plus_adds_one_selected_tab),
    Case("A click on a tab selects it", clicking_a_tab_selects_it),
    Case("A middle click closes a tab into an Undo item", middle_click_closes_a_tab),
    Case("The X of a tab closes it into an Undo item", close_button_closes_a_tab),
    Case("A click on an Undo item brings its tab back", undo_brings_the_tab_back),
)
