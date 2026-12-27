from cases.case import Case
from cases.case_context import CaseContext
from cases.geometry import point_in
from cases.new_tab_page import FOUND_PANEL
from cases.page_cases import CONTENTS, use_contents
from cases.panel_cases import HIDE_PANEL, hide_panel
from cases.panel_page import buttons_named, open_page_with_a_panel
from cases.target_profile import TargetProfile
from driver.control import Control
from driver.key import Key
from driver.point import Point

# The button in the header of the panel of the page that opens the menu of its places, and how far left of it the cases
# press on the header, in pixels.
MOVE_BUTTON = f"Move {FOUND_PANEL}"
BESIDE_THE_BUTTON = 8

# Where the cases let go of the panel, as fractions of the width and the height of the window: at the right and at the
# left side of the page, clear of its edges.
RIGHT_SIDE = (0.85, 0.6)
LEFT_SIDE = (0.15, 0.6)

# The selector of what a panel of a page holds, of which only that of the open panel shows.
PANEL_CONTENTS = ".panel-body"


# The button that opens the menu of the places of the panel, once the panel shows.
def _move_button(context: CaseContext) -> Control:
    button, = context.wait("look for the panel", f"a button {MOVE_BUTTON!r}",
        lambda: buttons_named(context, MOVE_BUTTON), lambda buttons: len(buttons) == 1)
    return button


# How far that button lies from the left edge of the window.
def _place(context: CaseContext) -> float:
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
    context.settle("release the panel at the right side", "the panel there", lambda: _place(context),
        lambda place: place > middle)


# A drag of the header of a panel from the left side of its page to the right side leaves it where it is while the
# button is held, and the release moves it there. A drag back that Escape ends leaves the panel at the right side, also
# after the release. The same drag without Escape then moves the panel back, so the one before it had begun.
def dragging_a_panel_moves_it(context: CaseContext) -> None:
    open_page_with_a_panel(context)
    middle = context.window().bounds.center.left
    _drag(context, RIGHT_SIDE)
    context.hold("drag the panel to the right side", "the panel at the left side", lambda: _place(context),
        lambda place: place < middle)
    _release_at_the_right(context)
    _drag(context, LEFT_SIDE)
    context.actions.press_keys(Key.ESCAPE)
    context.actions.release()
    context.hold("press Escape during a drag to the left side", "the panel at the right side", lambda: _place(context),
        lambda place: place > middle)
    _drag(context, LEFT_SIDE)
    context.actions.release()
    context.settle("release the panel at the left side", "the panel there", lambda: _place(context),
        lambda place: place < middle)


# A panel keeps the typed text, the selected text, the scroll position of a box inside it and the focus when a drag
# moves it, and has them again when its strip opens it after the button in its header hid it.
def moved_panel_keeps_its_contents(context: CaseContext) -> None:
    open_page_with_a_panel(context)
    _move_button(context)
    contents = context.page_contents("put contents into the panel")
    contents.put(PANEL_CONTENTS, CONTENTS)
    before = use_contents(context, contents, CONTENTS)
    _drag(context, RIGHT_SIDE)
    _release_at_the_right(context)
    context.settle("move the panel", f"{before} unchanged", lambda: contents.read(CONTENTS),
        lambda state: state == before)
    hide_button, = buttons_named(context, HIDE_PANEL)
    strip = hide_panel(context, hide_button)
    context.actions.click(strip.bounds.center)
    context.settle("open the moved panel by its strip", f"{before} unchanged", lambda: contents.read(CONTENTS),
        lambda state: state == before)


# The cases of the moves of a panel on the target.
def panel_move_cases(profile: TargetProfile) -> tuple[Case, ...]:
    drag = Case("Dragging a panel by its header moves it, and Escape leaves it", dragging_a_panel_moves_it)

    if not profile.brings_contents:
        return (drag,)

    return (drag, Case("A moved panel keeps its text, selection, scroll position and focus",
        moved_panel_keeps_its_contents))
