from cases.case import Case
from cases.case_context import FIRST_TAB, LAST_TAB, TAB_WORDS, CaseContext
from cases.contents_steps import use_contents_in_first_tab, wait_unchanged
from cases.docking_cases import first_page, first_page_docked, wait_pages
from cases.tab_cases import drag_first_tab_after_second
from driver.point import Point

# How far inside the left edge of the window the drag releases a tab, in pixels of the screen.
NEAR_EDGE = 40

# The step that releases the first tab at the left edge, and the one that releases it over the middle.
RELEASE_AT_EDGE = "release tab 1 at the left edge"
RELEASE_OVER_MIDDLE = "release tab 1 over the middle"

# The names of the cases of the drag that docks a tab.
DRAG_CASE_NAME = "Dragging a tab docks it and brings it back"
DRAGGED_CONTENTS_CASE_NAME = "A page keeps its contents while a drag docks its tab"


# A drag of the first tab past the second and then to the left edge of the window docks the tab there: its page shows at
# the left with the keys, beside the page of the last tab, and the tab has its place in the strip from before the drag.
# A drag to the middle of the window brings the page back there.
def dragging_a_tab_docks_it_and_brings_it_back(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(FIRST_TAB)
    drag_first_tab_after_second(context)
    context.actions.move(near_left_edge(context))
    wait_pages(context, "drag tab 1 to the left edge", first_page())
    context.actions.release()
    wait_pages(context, RELEASE_AT_EDGE, first_page_docked())
    _drag_first_tab(context, context.window().bounds.center)
    wait_pages(context, RELEASE_OVER_MIDDLE, first_page())


# The page of the first tab keeps the typed text, the selected text, the scroll position of a box inside it and the
# focus while a drag docks its tab and another one brings the tab back.
def page_keeps_its_contents_while_a_drag_docks_its_tab(context: CaseContext) -> None:
    contents, before = use_contents_in_first_tab(context)

    for step, point, is_docked in ((RELEASE_AT_EDGE, near_left_edge(context), True),
        (RELEASE_OVER_MIDDLE, context.window().bounds.center, False)):
        _drag_first_tab(context, point)
        context.wait(step, "the page of tab 3 beside that of tab 1" if is_docked else "the page of tab 1 alone",
            lambda: [box.value for box in context.locators().search_boxes()],
            lambda texts: (TAB_WORDS[LAST_TAB] in texts) == is_docked)
        wait_unchanged(context, contents, step, before)


# A point near the left edge of the window, halfway down.
def near_left_edge(context: CaseContext) -> Point:
    return Point(context.locators().tab_list().bounds.left + NEAR_EDGE, context.window().bounds.center.top)


# Drags the first tab to the point and releases it there.
def _drag_first_tab(context: CaseContext, point: Point) -> None:
    context.actions.press(context.strip().tab(FIRST_TAB).bounds.center)
    context.actions.move(point)
    context.actions.release()


# The cases of the drag that docks a tab.
DRAG_CASES = (
    Case(DRAG_CASE_NAME, dragging_a_tab_docks_it_and_brings_it_back),
    Case(DRAGGED_CONTENTS_CASE_NAME, page_keeps_its_contents_while_a_drag_docks_its_tab, needs_page_orders=True),
)
