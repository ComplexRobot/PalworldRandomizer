from itertools import pairwise

from cases.case import Case
from cases.case_context import FIRST_TAB, LAST_TAB, TAB_WORDS, CaseContext
from cases.geometry import bottom, right
from cases.page_cases import CONTENTS, PAGE, use_contents
from cases.search_cases import TYPED
from cases.tab_cases import wait_menu_closed
from cases.target_profile import TargetProfile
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


# The menu of the first tab docks it at the left edge, where its page then shows beside that of the last tab, which
# keeps the keys. A click into the docked page brings it into use, and it takes typed text. The menu brings the tab back
# to the middle and into use, although the page in the middle was in use before. Each page keeps its text all the time.
def menu_docks_a_tab_and_brings_it_back(context: CaseContext) -> None:
    dock_left = DOCK_ROWS[WindowEdge.LEFT]
    first_word, _, last_word = TAB_WORDS
    context.prepare_tabs()
    pick_in_tab_menu(context, FIRST_TAB, dock_left)
    wait_pages(context, f"click {dock_left!r}", f"{LAST_SELECTED}; {first_word}{BESIDE}{last_word}{FOCUSED_MARK}")
    docked, _ = context.locators().search_boxes()
    context.actions.click(docked.bounds.center)
    wait_pages(context, "click into the page of tab 1",
        f"{FIRST_SELECTED}; {first_word}{FOCUSED_MARK}{BESIDE}{last_word}")
    context.actions.type_text(TYPED)
    text = first_word + TYPED
    wait_pages(context, f"type {TYPED!r}", f"{FIRST_SELECTED}; {text}{FOCUSED_MARK}{BESIDE}{last_word}")
    context.click_tab(LAST_TAB)
    wait_pages(context, "click tab 3", f"{LAST_SELECTED}; {text}{BESIDE}{last_word}{FOCUSED_MARK}")
    pick_in_tab_menu(context, FIRST_TAB, UNDOCK)
    wait_pages(context, f"click {UNDOCK!r}", f"{FIRST_SELECTED}; {text}{FOCUSED_MARK}")
    context.click_tab(LAST_TAB)
    context.wait_selected("click tab 3 without a docked tab", LAST_TAB, last_word)


# The page of the first tab keeps the typed text, the selected text, the scroll position of a box inside it and the
# focus while its tab docks and moves to another edge, another tab docks and closes, and its tab comes back to the
# middle. After each step, the pages stand where it puts them.
def page_keeps_its_contents_around_docked_tabs(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(FIRST_TAB)
    first_word, middle_word, last_word = TAB_WORDS
    contents = context.page_contents("put contents into the page of tab 1")
    contents.put(PAGE, CONTENTS)
    before = use_contents(context, contents, CONTENTS)

    # Requires that the step leaves the contents as they were before the first one, and the search boxes of the pages in
    # the rows, from the top, each from the left.
    def wait_unchanged(step: str, *rows: tuple[str, ...]) -> None:
        context.settle(step, "the contents unchanged", lambda: contents.read(CONTENTS), lambda state: state == before)
        context.wait(step, f"the pages in the rows {rows}", lambda: _page_areas(context),
            lambda areas: _stand_in_rows(areas, rows))

    # Picks the row in the menu of the tab at the place, which leaves the contents unchanged and the pages in the rows.
    def pick(index: int, name: str, *rows: tuple[str, ...]) -> None:
        pick_in_tab_menu(context, index, name)
        wait_unchanged(f"click {name!r}", *rows)

    pick(FIRST_TAB, DOCK_ROWS[WindowEdge.LEFT], (first_word, last_word))
    pick(FIRST_TAB, DOCK_ROWS[WindowEdge.RIGHT], (last_word, first_word))
    pick(LAST_TAB, DOCK_ROWS[WindowEdge.TOP], (last_word,), (middle_word, first_word))
    context.actions.click(context.strip().tab(LAST_TAB).bounds.center, MouseButton.MIDDLE)
    wait_unchanged("close tab 3", (middle_word, first_word))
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


# Right-clicks the tab at the place, counting from 0, clicks the row of the name in its menu and waits until the menu is
# closed.
def pick_in_tab_menu(context: CaseContext, index: int, name: str) -> None:
    context.actions.click(context.strip().tab(index).bounds.center, MouseButton.RIGHT)
    row, *_ = context.wait(f"right-click tab {index + 1}", f"the row {name!r} of the menu",
        lambda: context.locators().named(name), bool)
    context.actions.click(row.bounds.center)
    wait_menu_closed(context, f"click {name!r}")


# Requires that the step leaves the strip and the pages that show as _pages tells them.
def wait_pages(context: CaseContext, step: str, expected: str) -> None:
    context.settle(step, expected, lambda: _pages(context), lambda pages: pages == expected)


# The strip and then the text of the search box of each page that shows, from the left, such as
# "tab*, tab, plus; one* | two".
def _pages(context: CaseContext) -> str:
    locators = context.locators()
    text = f"{locators.strip()!r}; "
    end = None

    for box in locators.search_boxes():
        if end is not None:
            text += BESIDE if end <= box.bounds.left else NOT_BESIDE

        text += box.value + (FOCUSED_MARK if box.focused else "")
        end = right(box.bounds)

    return text


# The cases of the docked tabs on the target.
def docking_cases(profile: TargetProfile) -> tuple[Case, ...]:
    kept = Case("A page keeps its contents while tabs dock, close and come back",
        page_keeps_its_contents_around_docked_tabs)
    return (Case("The menu of a tab docks it and brings it back", menu_docks_a_tab_and_brings_it_back),
        *((kept,) if profile.brings_contents else ()))
