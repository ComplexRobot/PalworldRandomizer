from collections.abc import Callable
from dataclasses import replace

from cases.browser import Browser
from cases.case import Case
from cases.case_context import FIRST_TAB, TAB_WORDS, CaseContext
from cases.geometry import right
from cases.locators import Locators
from cases.new_tab_page import FOUND_PAGE, FOUND_PANEL
from cases.operating_system import OperatingSystem
from cases.panel_cases import HIDE_PANEL, PRESS_SPACE, SPACE, open_panel, wait_hidden, wait_opened
from cases.panel_move_cases import MOVE_BUTTON
from cases.panel_page import buttons_named
from cases.shortcut import Chord, chord_text
from cases.window_edge import DOCK_ROWS, UNDOCK, WindowEdge
from driver.control import Control
from driver.key import Key
from driver.role import Role
from driver.step_failure import StepFailure

# The rows of the menu that moves a panel: the one of the place where the panel stands at first, and the next one.
LEFT_EDGE = "Left edge"
RIGHT_EDGE = "Right edge"

# The keys that open the menu of a control. Those of a Mac work since macOS 15.
MENU_KEYS: Chord = (Key.SHIFT, Key.F10)
MAC_MENU_KEYS: Chord = (Key.CONTROL, Key.ENTER)

# The most presses with which the case goes from one control to another. The longest way needs nine, down the menu of a
# tab.
MOST_PRESSES = 14

# The least distance by which a press moves the border, and by how much two places may miss each other, in pixels.
LEAST_DISTANCE = 4
ROUNDING = 2

# What the case then sees of the tabs and the pages, as _pages tells it: the first tab docked beside the opened page,
# and back in the middle.
DOCKED = f"tab, tab*, plus; {TAB_WORDS[FIRST_TAB]} at the left side; {FOUND_PAGE}; the keys on tab 1"
UNDOCKED = f"tab*, tab, plus; {TAB_WORDS[FIRST_TAB]}; the keys on tab 1"


# The keys alone do all that docking offers, and each step leaves the keys where the user can go on. In an opened page,
# they hide the panel and open it again, make it wider by its border and move it to the other side by the menu in its
# header. They then go up to the tabs, dock the first one beside the page by its menu and bring it back. The mouse only
# prepares the tabs and opens the page.
def keys_alone_dock(context: CaseContext) -> None:
    context.type_in_search(TAB_WORDS[FIRST_TAB])
    context.add_tab()
    hide_button = open_panel(context)
    _hide_and_open_the_panel(context, hide_button)
    _widen_the_panel(context, hide_button)
    _move_the_panel(context)
    _dock_the_first_tab(context)


# Goes to the button that hides the panel, presses it and then the strip in the place of the panel.
def _hide_and_open_the_panel(context: CaseContext, hide_button: Control) -> None:
    _go_to(context, _button_keys(context), HIDE_PANEL, lambda control: control.name == HIDE_PANEL)
    context.actions.press_keys(SPACE)
    wait_hidden(context, f"press Space on {HIDE_PANEL!r}")
    context.actions.press_keys(SPACE)
    wait_opened(context, PRESS_SPACE, hide_button)


# Goes on to the border beside the panel and moves it to the right. The button at the end of the panel follows it.
def _widen_the_panel(context: CaseContext, hide_button: Control) -> None:
    border = _go_to(context, (Key.TAB,), "the border of the panel", _is_border)

    # How far the border and the button moved, or None while the border has no keys or the button does not show.
    def distances() -> tuple[float, float] | None:
        borders = [control for control in _with_keys(context) if _is_border(control)]
        buttons = buttons_named(context, HIDE_PANEL)
        return (borders[0].bounds.left - border.bounds.left, buttons[0].bounds.left - hide_button.bounds.left) \
            if borders and buttons else None

    context.actions.press_keys(Key.RIGHT)
    context.settle("press Right on the border of the panel",
        "the border with the keys further right, and the end of the panel as well", distances,
        lambda moved: moved is not None and moved[0] >= LEAST_DISTANCE and abs(moved[1] - moved[0]) <= ROUNDING)


# Goes back to the button that opens the menu of the places of the panel, and picks the right edge there.
def _move_the_panel(context: CaseContext) -> None:
    _go_to(context, _button_keys(context, Key.SHIFT), MOVE_BUTTON, lambda control: control.name == MOVE_BUTTON)
    context.actions.press_keys(Key.ENTER)
    context.wait(f"press Enter on {MOVE_BUTTON!r}", f"the row {LEFT_EDGE!r} with the keys",
        lambda: _with_keys(context), lambda rows: [row.name for row in rows] == [LEFT_EDGE])
    _pick(context, RIGHT_EDGE)
    middle = context.window().bounds.center.left
    context.settle(f"press Enter on {RIGHT_EDGE!r}", "the panel at the right side, with the keys on the button of its "
        "menu", lambda: [(button.bounds.left > middle, button.focused) for button in
            buttons_named(context, MOVE_BUTTON)], lambda states: states == [(True, True)])


# Goes up to the selected tab and on to the first one, docks this one at the left edge and brings it back.
def _dock_the_first_tab(context: CaseContext) -> None:
    dock_left = DOCK_ROWS[WindowEdge.LEFT]
    _go_to(context, (Key.SHIFT, Key.TAB), "the selected tab",
        lambda control: control.role is Role.TAB and control.selected)
    context.actions.press_keys(Key.LEFT)
    context.wait("press Left on tab 2", "the keys on tab 1", lambda: _first_tab_has_keys(context.locators()), bool)

    for row, expected in ((dock_left, DOCKED), (UNDOCK, UNDOCKED)):
        _open_tab_menu(context)
        _pick(context, row)
        context.settle(f"press Enter on {row!r}", expected, lambda: _pages(context),
            lambda pages: pages == expected)


# Opens the menu of the first tab, which has the keys, and requires a row of the menu with the keys.
def _open_tab_menu(context: CaseContext) -> None:
    keys = MAC_MENU_KEYS if context.profile.operating_system is OperatingSystem.MACOS else MENU_KEYS
    context.actions.press_keys(*keys)
    context.wait(f"press {chord_text(keys)} on tab 1", "a row of the menu with the keys",
        lambda: _with_keys(context), lambda rows: [row.role for row in rows] == [Role.OTHER])


# Goes down to the row in the open menu and picks it.
def _pick(context: CaseContext, name: str) -> None:
    _go_to(context, (Key.DOWN,), name, lambda control: control.name == name)
    context.actions.press_keys(Key.ENTER)


# Presses the keys again and again, each time once the last press moved the keyboard focus, until a control that accept
# takes has it, and returns this control.
def _go_to(context: CaseContext, keys: Chord, target: str, accept: Callable[[Control], bool]) -> Control:
    step = f"press {chord_text(keys)} until {target} has the keys"
    focused = _with_keys(context)

    for _ in range(MOST_PRESSES):
        before = focused
        context.actions.press_keys(*keys)
        focused = context.wait(step, "one other control with the keys after each press", lambda: _with_keys(context),
            lambda controls: len(controls) == 1 and controls != before)

        if accept(focused[0]):
            return focused[0]

    raise StepFailure(step, f"it to have them after at most {MOST_PRESSES} presses", f"{focused}")


# The controls with the keys, without those that they hold, which would fill the message of a failed step.
def _with_keys(context: CaseContext) -> list[Control]:
    return [replace(control, children=()) for control in context.locators().focused()]


# The key that goes to the next button, with the given modifiers held. Safari leaves out each button without a tabindex,
# unless Option is held or a setting says otherwise. The desktop app on a Mac turns this around: its web view, in which
# the wry library sets tabFocusesLinks, leaves such a button out while Option is held.
def _button_keys(context: CaseContext, *modifiers: Key) -> Chord:
    return (*modifiers, *((Key.ALT,) if context.profile.browser is Browser.SAFARI else ()), Key.TAB)


# Whether the control is the border beside the panel, which has the name of the panel, as its strip does.
def _is_border(control: Control) -> bool:
    return control.name == FOUND_PANEL and control.role is Role.SEPARATOR


# Whether the first tab has the keys.
def _first_tab_has_keys(locators: Locators) -> bool:
    return locators.strip().tab(FIRST_TAB).control.focused


# The strip, the text of each search box that shows with the left side of the window when it lies there, FOUND_PAGE when
# its panel shows, open or as a strip, and whether the first tab has the keys, as in DOCKED.
def _pages(context: CaseContext) -> str:
    locators = context.locators()
    middle = context.window().bounds.center.left
    boxes = [box.value + (" at the left side" if right(box.bounds) < middle else "")
        for box in locators.search_boxes()]
    page = [FOUND_PAGE] if locators.named(HIDE_PANEL) or locators.named(FOUND_PANEL) else []
    keys = ["the keys on tab 1"] if _first_tab_has_keys(locators) else []
    return "; ".join([repr(locators.strip()), *boxes, *page, *keys])


# The case of the keyboard, the same on every target.
DOCKING_KEYS_CASES = (Case("The keys alone hide, resize and move a panel and dock a tab", keys_alone_dock),)
