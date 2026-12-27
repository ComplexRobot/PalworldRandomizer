from cases.case import Case
from cases.case_context import FIRST_TAB, LAST_TAB, TAB_WORDS, CaseContext
from cases.docking_cases import BESIDE, FIRST_SELECTED, FOCUSED_MARK, wait_pages
from cases.page_cases import CONTENTS, PAGE, use_contents
from cases.tab_cases import drag_first_tab_after_second
from cases.target_profile import TargetProfile
from driver.point import Point

# How far inside the left edge of the window the drag releases a tab, in pixels of the screen.
NEAR_EDGE = 40

# The step that releases the first tab at the left edge, and the one that releases it over the middle.
RELEASE_AT_EDGE = "release tab 1 at the left edge"
RELEASE_OVER_MIDDLE = "release tab 1 over the middle"


# A drag of the first tab past the second and then to the left edge of the window docks the tab there: its page shows at
# the left with the keys, beside the page of the last tab, and the tab has its place in the strip from before the drag.
# A drag to the middle of the window brings the page back there.
def dragging_a_tab_docks_it_and_brings_it_back(context: CaseContext) -> None:
    first_page = f"{FIRST_SELECTED}; {TAB_WORDS[FIRST_TAB]}{FOCUSED_MARK}"
    context.prepare_tabs()
    context.click_tab(FIRST_TAB)
    drag_first_tab_after_second(context)
    context.actions.move(_near_left_edge(context))
    wait_pages(context, "drag tab 1 to the left edge", first_page)
    context.actions.release()
    wait_pages(context, RELEASE_AT_EDGE, f"{first_page}{BESIDE}{TAB_WORDS[LAST_TAB]}")
    _drag_first_tab(context, context.window().bounds.center)
    wait_pages(context, RELEASE_OVER_MIDDLE, first_page)


# The page of the first tab keeps the typed text, the selected text, the scroll position of a box inside it and the
# focus while a drag docks its tab and another one brings the tab back.
def page_keeps_its_contents_while_a_drag_docks_its_tab(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(FIRST_TAB)
    contents = context.page_contents("put contents into the page of tab 1")
    contents.put(PAGE, CONTENTS)
    before = use_contents(context, contents, CONTENTS)

    for step, point, is_docked in ((RELEASE_AT_EDGE, _near_left_edge(context), True),
        (RELEASE_OVER_MIDDLE, context.window().bounds.center, False)):
        _drag_first_tab(context, point)
        context.wait(step, "the page of tab 3 beside that of tab 1" if is_docked else "the page of tab 1 alone",
            lambda: [box.value for box in context.locators().search_boxes()],
            lambda texts: (TAB_WORDS[LAST_TAB] in texts) == is_docked)
        context.settle(step, "the contents unchanged", lambda: contents.read(CONTENTS), lambda state: state == before)


# A point near the left edge of the window, halfway down.
def _near_left_edge(context: CaseContext) -> Point:
    return Point(context.locators().tab_list().bounds.left + NEAR_EDGE, context.window().bounds.center.top)


# Drags the first tab to the point and releases it there.
def _drag_first_tab(context: CaseContext, point: Point) -> None:
    context.actions.press(context.strip().tab(FIRST_TAB).bounds.center)
    context.actions.move(point)
    context.actions.release()


# The cases of the drag that docks a tab on the target. The driver of the desktop app brings no contents into its page.
def drag_cases(profile: TargetProfile) -> tuple[Case, ...]:
    kept = Case("A page keeps its contents while a drag docks its tab",
        page_keeps_its_contents_while_a_drag_docks_its_tab)
    return (Case("Dragging a tab docks it and brings it back", dragging_a_tab_docks_it_and_brings_it_back),
        *(() if profile.is_desktop else (kept,)))
