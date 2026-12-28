from cases.case import Case
from cases.case_context import CaseContext
from cases.contents_steps import CONTENTS, use_new_contents, wait_unchanged
from cases.geometry import point_in
from cases.new_tab_page import FOUND_PANEL
from cases.panel_cases import HIDE_PANEL, hide_panel
from cases.panel_names import move_name
from cases.panel_page import open_page_with_a_panel
from driver.control import Control
from driver.key import Key
from driver.point import Point

# The button in the header of the panel of the page that opens the menu of its places, and how far left of it the cases
# press on the header, in pixels.
MOVE_BUTTON = move_name(FOUND_PANEL)
BESIDE_THE_BUTTON = 8

# Where the cases let go of the panel, as fractions of the width and the height of the window: at the right and at the
# left side of the page, clear of its edges.
RIGHT_SIDE = (0.85, 0.6)
LEFT_SIDE = (0.15, 0.6)

# The selector of what a panel of a page holds, of which only that of the open panel shows.
PANEL_CONTENTS = ".panel-body"

# The names of the cases of the drag of a panel and of the contents of a moved one.
PANEL_DRAG_CASE_NAME = "Dragging a panel by its header moves it, and Escape leaves it"
MOVED_CONTENTS_CASE_NAME = "A moved panel keeps its text, selection, scroll position and focus"


# The button that opens the menu of the places of the panel, once the panel shows.
def _move_button(context: CaseContext) -> Control:
    return context.wait_button("look for the panel", MOVE_BUTTON)


# The left edge of that button on the screen.
def _button_left(context: CaseContext) -> float:
    return _move_button(context).bounds.left


# Presses on the header left of its buttons and moves the pointer to the place in the window with the button held.
def _drag(context: CaseContext, place: tuple[float, float]) -> None:
    bounds = _move_button(context).bounds
    context.actions.press(Point(bounds.left - BESIDE_THE_BUTTON, bounds.center.top))
    context.actions.move(point_in(context.window().bounds, *place))


# Releases the button at the right side, and requires the panel there.
def _release_at_the_right(context: CaseContext) -> None:
    middle = context.window().bounds.center.left
    context.actions.release()
    context.settle("release the panel at the right side", "the panel there", lambda: _button_left(context),
        lambda left: left > middle)


# A drag of the header of a panel from the left side of its page to the right side leaves it where it is while the
# button is held, and the release moves it there. A drag back that Escape ends leaves the panel at the right side, also
# after the release. The same drag without Escape then moves the panel back, so the one before it had begun.
def dragging_a_panel_moves_it(context: CaseContext) -> None:
    open_page_with_a_panel(context)
    middle = context.window().bounds.center.left
    _drag(context, RIGHT_SIDE)
    context.hold("drag the panel to the right side", "the panel at the left side", lambda: _button_left(context),
        lambda left: left < middle)
    _release_at_the_right(context)
    _drag(context, LEFT_SIDE)
    context.actions.press_keys(Key.ESCAPE)
    context.actions.release()
    context.hold("press Escape during a drag to the left side", "the panel at the right side",
        lambda: _button_left(context), lambda left: left > middle)
    _drag(context, LEFT_SIDE)
    context.actions.release()
    context.settle("release the panel at the left side", "the panel there", lambda: _button_left(context),
        lambda left: left < middle)


# A panel keeps the typed text, the selected text, the scroll position of a box inside it and the focus when a drag
# moves it, and has them again when its strip opens it after the button in its header hid it.
def moved_panel_keeps_its_contents(context: CaseContext) -> None:
    open_page_with_a_panel(context)
    _move_button(context)
    contents = context.page_contents("put contents into the panel")
    before = use_new_contents(context, contents, PANEL_CONTENTS, CONTENTS)
    _drag(context, RIGHT_SIDE)
    _release_at_the_right(context)
    wait_unchanged(context, contents, "move the panel", before)
    hide_button, = context.locators().buttons(HIDE_PANEL)
    strip = hide_panel(context, hide_button)
    context.actions.click(strip.bounds.center)
    wait_unchanged(context, contents, "open the moved panel by its strip", before)


# The cases of the moves of a panel.
PANEL_MOVE_CASES = (
    Case(PANEL_DRAG_CASE_NAME, dragging_a_panel_moves_it),
    Case(MOVED_CONTENTS_CASE_NAME, moved_panel_keeps_its_contents, needs_page_orders=True),
)
