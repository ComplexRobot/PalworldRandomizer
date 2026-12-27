from cases.case import Case
from cases.case_context import CaseContext
from cases.geometry import point_in
from cases.new_tab_page import FOUND_PAGE, FOUND_PANEL, PAGES, SEARCH
from driver.control import Control
from driver.key import Key
from driver.point import Point
from driver.role import Role

# The button in the header of the panel of FOUND_PAGE that opens the menu of its places, and how far left of it the case
# presses on the header, in pixels.
MOVE_BUTTON = f"Move {FOUND_PANEL}"
BESIDE_THE_BUTTON = 8

# Where the case lets go of the panel, as fractions of the width and the height of the window: at the right and at the
# left side of the page, clear of its edges.
RIGHT_SIDE = (0.85, 0.6)
LEFT_SIDE = (0.15, 0.6)


# Opens FOUND_PAGE from the New Tab page by its button, once a search has left this button alone, and returns the button
# in the header of its panel.
def open_page_with_a_panel(context: CaseContext) -> Control:
    context.type_in_search(SEARCH)
    page, = context.wait(f"type {SEARCH!r}", f"the page button {FOUND_PAGE!r} alone", lambda: _page_buttons(context),
        lambda buttons: [button.name for button in buttons] == [FOUND_PAGE])
    context.actions.click(page.bounds.center)
    button, = context.wait(f"open {FOUND_PAGE!r}", f"a button {MOVE_BUTTON!r}", lambda: _buttons(context, MOVE_BUTTON),
        lambda buttons: len(buttons) == 1)
    return button


# The buttons of the pages before SETTINGS_PAGE, whose name the button at the end of the strip has too.
def _page_buttons(context: CaseContext) -> list[Control]:
    return _buttons(context, *PAGES[:-1])


# The buttons with one of the names.
def _buttons(context: CaseContext, *names: str) -> list[Control]:
    return [control for name in names for control in context.locators().named(name) if control.role == Role.BUTTON]


# How far the button in the header of the panel lies from the left edge of the window.
def _place(context: CaseContext) -> float:
    button, = context.wait("look for the panel", f"a button {MOVE_BUTTON!r}", lambda: _buttons(context, MOVE_BUTTON),
        lambda buttons: len(buttons) == 1)
    return button.bounds.left


# Presses on the header left of its buttons and moves the pointer to the point with the button held.
def _drag(context: CaseContext, button: Control, end: Point) -> None:
    context.actions.press(Point(button.bounds.left - BESIDE_THE_BUTTON, button.bounds.center.top))
    context.actions.move(end)


# A drag of the header of a panel from the left side of its page to the right side leaves it where it is while the
# button is held, and the release moves it there. A drag back that Escape ends leaves the panel at the right side, also
# after the release.
def dragging_a_panel_moves_it(context: CaseContext) -> None:
    button = open_page_with_a_panel(context)
    window = context.window().bounds
    middle = window.center.left
    _drag(context, button, point_in(window, *RIGHT_SIDE))
    context.hold("drag the panel to the right side", "the panel at the left side", lambda: _place(context),
        lambda place: place < middle)
    context.actions.release()
    context.settle("release the panel at the right side", "the panel there", lambda: _place(context),
        lambda place: place > middle)
    button, = _buttons(context, MOVE_BUTTON)
    _drag(context, button, point_in(window, *LEFT_SIDE))
    context.actions.press_keys(Key.ESCAPE)
    context.actions.release()
    context.hold("press Escape during a drag to the left side", "the panel at the right side", lambda: _place(context),
        lambda place: place > middle)


# The case of the moves of a panel, the same on every target.
PANEL_MOVE_CASES = (Case("Dragging a panel by its header moves it, and Escape leaves it", dragging_a_panel_moves_it),)
