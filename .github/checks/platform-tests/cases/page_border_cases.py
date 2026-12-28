from dataclasses import replace

from cases.border_cases import TOLERANCE, bring_border_back, drag_border, require_border
from cases.case import Case
from cases.case_context import FIRST_TAB, LAST_TAB, TAB_WORDS, CaseContext
from cases.contents_state import ContentsState
from cases.contents_steps import CONTENTS, PAGE, use_new_contents
from cases.docking_cases import BESIDE, LAST_SELECTED, dock_first_tab_left, wait_pages
from cases.new_tab_page import NEW_TAB
from cases.tab_menu import pick_in_tab_menu
from cases.window_edge import DOCK_ROWS, WindowEdge
from driver.control import Control
from driver.key import Key

# The label of the text box that a case brings into the page beside the docked one.
OTHER_CONTENTS = "Other text box of the tests"

# The step of the cases that drags the border.
DRAG = "drag the border between the pages"

# The names of the cases of the border between two pages.
PAGE_BORDER_CASE_NAME = "Dragging a border changes the sizes of the pages beside it"
BORDER_CONTENTS_CASE_NAME = "Two pages keep their contents while the border between them moves"


# The user docks the first tab at the left edge and drags the border between its page and that of the last tab. Both
# pages follow, and the last tab stays in use. During a second drag, Escape brings the border back. The arrow keys then
# move it, because it has the keys.
def dragging_a_border_changes_the_sizes_of_the_pages(context: CaseContext) -> None:
    first_word, _, last_word = TAB_WORDS
    dock_first_tab_left(context)
    before = context.locators().search_boxes()
    drag_border(context, NEW_TAB)
    context.wait(DRAG, "a wider search box in the docked page, and that of the other page further right",
        lambda: context.locators().search_boxes(), lambda boxes: _follow(before, boxes))
    wait_pages(context, DRAG, f"{LAST_SELECTED}; {first_word}{BESIDE}{last_word}")
    bring_border_back(context, NEW_TAB)
    _move_border_by_keys(context)


# Two pages beside each other keep the typed text, the selected text and the scroll position of a box inside them while
# the border between them moves by the mouse and by a key.
def pages_keep_their_contents_beside_a_border(context: CaseContext) -> None:
    context.prepare_tabs()
    contents = context.page_contents("put contents into the pages of tab 1 and tab 3")
    before = {}

    for index, name in ((LAST_TAB, OTHER_CONTENTS), (FIRST_TAB, CONTENTS)):
        context.click_tab(index)
        before[name] = use_new_contents(context, contents, PAGE, name)

    pick_in_tab_menu(context, FIRST_TAB, DOCK_ROWS[WindowEdge.LEFT])
    kept = _with_keys_in_border(before[CONTENTS], before[OTHER_CONTENTS])

    # Requires that the step leaves both contents as they were, with the keys in the border.
    def wait_unchanged(step: str) -> None:
        context.settle(step, "the contents of both pages unchanged",
            lambda: (contents.read(CONTENTS), contents.read(OTHER_CONTENTS)), lambda states: states == kept)

    drag_border(context, NEW_TAB)
    wait_unchanged(DRAG)
    bring_border_back(context, NEW_TAB)
    wait_unchanged("press Escape during a drag of the border between the pages")
    _move_border_by_keys(context)
    wait_unchanged("press the arrow keys in the border between the pages")


# Presses Right and then Left in the border with the keys, and requires that it moves to the right and back.
def _move_border_by_keys(context: CaseContext) -> None:
    start = context.locators().border(NEW_TAB).bounds.center
    context.actions.press_keys(Key.RIGHT)
    context.wait("press Right", "the border further right",
        lambda: context.locators().border(NEW_TAB).bounds.center.left, lambda left: left > start.left + TOLERANCE)
    context.actions.press_keys(Key.LEFT)
    require_border(context, NEW_TAB, "press Left", start, context.wait)


# Whether the search box of the docked page is wider than before, and that of the page beside it further right.
def _follow(before: list[Control], boxes: list[Control]) -> bool:
    if len(boxes) != len(before):
        return False

    docked, other = (box.bounds for box in boxes)
    docked_before, other_before = (box.bounds for box in before)
    return docked.width > docked_before.width + TOLERANCE and other.left > other_before.left + TOLERANCE


# The states while the border between the pages has the keys.
def _with_keys_in_border(*states: ContentsState) -> tuple[ContentsState, ...]:
    return tuple(replace(state, focused=NEW_TAB) for state in states)


# The cases of the border between two pages.
PAGE_BORDER_CASES = (
    Case(PAGE_BORDER_CASE_NAME, dragging_a_border_changes_the_sizes_of_the_pages),
    Case(BORDER_CONTENTS_CASE_NAME, pages_keep_their_contents_beside_a_border, needs_page_orders=True),
)
