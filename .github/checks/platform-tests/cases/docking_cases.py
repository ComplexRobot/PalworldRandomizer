from itertools import pairwise

from cases.case import Case
from cases.case_context import FIRST_TAB, LAST_TAB, TAB_WORDS, CaseContext
from cases.contents_steps import CONTENTS, use_contents_in_first_tab, wait_unchanged
from cases.geometry import bottom, right
from cases.search_cases import TYPED
from cases.tab_menu import pick_in_tab_menu
from cases.window_edge import DOCK_ROWS, UNDOCK, WindowEdge
from driver.mouse_button import MouseButton
from driver.rectangle import Rectangle

# The strip of prepare_tabs with the first tab selected, and with the last one, as StripView tells it.
FIRST_SELECTED = "tab*, tab, tab, plus"
LAST_SELECTED = "tab, tab, tab*, plus"

# What _pages puts between the text of a search box and that of the next one: right of it, or below or above it.
BESIDE = " | "
NOT_BESIDE = " / "

# The mark after the text of the search box with the keys.
FOCUSED_MARK = "*"

# The names of the cases of the docked tabs.
DOCKING_CASE_NAME = "The menu of a tab docks it and brings it back"
DOCKED_CONTENTS_CASE_NAME = "A page keeps its contents while tabs dock, close and come back"


# What _pages tells while the first tab, with the text in its search box, is in use and its page shows alone.
def first_page(text: str = TAB_WORDS[FIRST_TAB]) -> str:
    return f"{FIRST_SELECTED}; {text}{FOCUSED_MARK}"


# What _pages tells while the first tab, with the text in its search box, is in use and docked left of the last one.
def first_page_docked(text: str = TAB_WORDS[FIRST_TAB]) -> str:
    return f"{first_page(text)}{BESIDE}{TAB_WORDS[LAST_TAB]}"


# What _pages tells while the last tab is in use and the first one, with the text in its search box, docked left of it.
def last_page_beside(text: str = TAB_WORDS[FIRST_TAB]) -> str:
    return f"{LAST_SELECTED}; {text}{BESIDE}{TAB_WORDS[LAST_TAB]}{FOCUSED_MARK}"


# Prepares the tabs and docks the first one at the left edge by its menu. Its page then shows beside that of the last
# tab, which keeps the keys.
def dock_first_tab_left(context: CaseContext) -> None:
    dock_left = DOCK_ROWS[WindowEdge.LEFT]
    context.prepare_tabs()
    pick_in_tab_menu(context, FIRST_TAB, dock_left)
    wait_pages(context, f"click {dock_left!r}", last_page_beside())


# The menu of the first tab docks it at the left edge, where its page then shows beside that of the last tab, which
# keeps the keys. A click into the docked page brings it into use, and it takes typed text. The menu brings the tab back
# to the middle and into use, although the page in the middle was in use before. Each page keeps its text all the time.
def menu_docks_a_tab_and_brings_it_back(context: CaseContext) -> None:
    dock_first_tab_left(context)
    docked, _ = context.locators().search_boxes()
    context.actions.click(docked.bounds.center)
    wait_pages(context, "click into the page of tab 1", first_page_docked())
    context.actions.type_text(TYPED)
    text = TAB_WORDS[FIRST_TAB] + TYPED
    wait_pages(context, f"type {TYPED!r}", first_page_docked(text))
    context.click_tab(LAST_TAB)
    wait_pages(context, "click tab 3", last_page_beside(text))
    pick_in_tab_menu(context, FIRST_TAB, UNDOCK)
    wait_pages(context, f"click {UNDOCK!r}", first_page(text))
    context.click_tab(LAST_TAB)
    context.wait_selected("click tab 3 without a docked tab", LAST_TAB, TAB_WORDS[LAST_TAB])


# The page of the first tab keeps the typed text, the selected text, the scroll position of a box inside it and the
# focus while its tab docks and moves to another edge, another tab docks and closes, and its tab comes back to the
# middle. After each step, the pages stand where it puts them.
def page_keeps_its_contents_around_docked_tabs(context: CaseContext) -> None:
    first_word, middle_word, last_word = TAB_WORDS
    contents, before = use_contents_in_first_tab(context)

    # Requires that the step leaves the contents as they were before the first one, and the search boxes of the pages in
    # the rows, from the top, each from the left.
    def wait_in_rows(step: str, *rows: tuple[str, ...]) -> None:
        wait_unchanged(context, contents, step, before)
        context.wait(step, f"the pages in the rows {rows}", lambda: _page_areas(context),
            lambda areas: _stand_in_rows(areas, rows))

    # Picks the row in the menu of the tab at the place, which leaves the contents unchanged and the pages in the rows.
    def pick(index: int, name: str, *rows: tuple[str, ...]) -> None:
        pick_in_tab_menu(context, index, name)
        wait_in_rows(f"click {name!r}", *rows)

    pick(FIRST_TAB, DOCK_ROWS[WindowEdge.LEFT], (first_word, last_word))
    pick(FIRST_TAB, DOCK_ROWS[WindowEdge.RIGHT], (last_word, first_word))
    pick(LAST_TAB, DOCK_ROWS[WindowEdge.TOP], (last_word,), (middle_word, first_word))
    context.actions.click(context.strip().tab(LAST_TAB).bounds.center, MouseButton.MIDDLE)
    wait_in_rows("close tab 3", (middle_word, first_word))
    pick(FIRST_TAB, UNDOCK, (first_word,))


# The area of the search box of each page that shows, by its text. The text box of the contents is none of them.
def _page_areas(context: CaseContext) -> dict[str, Rectangle]:
    return {box.value: box.bounds for box in context.locators().search_boxes() if box.name != CONTENTS}


# Whether the areas are those of the rows alone: each beside the one before it in its row, and the first one of each row
# below that of the row before. A page can be scrolled down, so only the first one tells the height of its row.
def _stand_in_rows(areas: dict[str, Rectangle], rows: tuple[tuple[str, ...], ...]) -> bool:
    if areas.keys() != {word for row in rows for word in row}:
        return False

    beside = [right(areas[before]) <= areas[after].left for row in rows for before, after in pairwise(row)]
    below = [bottom(areas[upper[0]]) <= areas[lower[0]].top for upper, lower in pairwise(rows)]
    return all([*beside, *below])


# Requires that the step leaves the strip and the pages that show as _pages tells them.
def wait_pages(context: CaseContext, step: str, expected: str) -> None:
    context.settle(step, expected, lambda: _pages(context), lambda pages: pages == expected)


# The strip and then the text of the search box of each page that shows, from the left, such as
# "tab*, tab, plus; one* | two".
def _pages(context: CaseContext) -> str:
    locators = context.locators()
    boxes = locators.search_boxes()
    texts = [box.value + (FOCUSED_MARK if box.focused else "") for box in boxes]
    marks = [BESIDE if right(before.bounds) <= after.bounds.left else NOT_BESIDE for before, after in pairwise(boxes)]
    return f"{locators.strip()!r}; " + "".join(mark + text for mark, text in zip(["", *marks], texts, strict=False))


# The cases of the docked tabs.
DOCKING_CASES = (
    Case(DOCKING_CASE_NAME, menu_docks_a_tab_and_brings_it_back),
    Case(DOCKED_CONTENTS_CASE_NAME, page_keeps_its_contents_around_docked_tabs, needs_page_orders=True),
)
