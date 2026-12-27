from cases.case_context import FIRST_TAB, CaseContext
from cases.state_check import StateCheck
from driver.control import Control
from driver.mouse_button import MouseButton

# The row in the menu of a tab that moves it to the right.
MOVE_RIGHT = "Move right"


# Requires, by the check, that the step opened the menu of a tab, and returns the row of the name in it.
def require_menu_open(context: CaseContext, step: str, name: str, check: StateCheck[list[Control]]) -> Control:
    row, *_ = check(step, "the menu of the tab open", lambda: context.locators().named(name), bool)
    return row


# Right-clicks the first tab, requires that its menu opens and stays open, and returns the row MOVE_RIGHT of it.
def open_first_tab_menu(context: CaseContext) -> Control:
    return _open_tab_menu(context, FIRST_TAB, MOVE_RIGHT, context.settle)


# Right-clicks the tab at the place, counting from 0, and picks the row of the name in its menu.
def pick_in_tab_menu(context: CaseContext, index: int, name: str) -> None:
    pick_row(context, _open_tab_menu(context, index, name, context.wait))


# Clicks the row of the open menu of a tab, and waits until the menu is closed.
def pick_row(context: CaseContext, row: Control) -> None:
    context.actions.click(row.bounds.center)
    wait_menu_closed(context, f"click {row.name!r}")


# Waits until the step has closed the menu of a tab.
def wait_menu_closed(context: CaseContext, step: str) -> None:
    context.wait(step, "the menu closed", lambda: context.locators().named(MOVE_RIGHT), lambda rows: not rows)


# Right-clicks the tab at the place, counting from 0, requires its menu open by the check, and returns the row of the
# name in it.
def _open_tab_menu(context: CaseContext, index: int, name: str, check: StateCheck[list[Control]]) -> Control:
    context.actions.click(context.strip().tab(index).bounds.center, MouseButton.RIGHT)
    return require_menu_open(context, f"right-click tab {index + 1}", name, check)
