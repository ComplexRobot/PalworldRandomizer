from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role


# The control that holds the app window's content, holding the children.
def content(*children: Control) -> Control:
    return Control(Role.DOCUMENT, "Palworld Randomizer", Rectangle(40, 40, 900, 600), "", None, False, False,
        children)


# A tab with the name.
def tab(name: str, selected: bool) -> Control:
    return Control(Role.TAB, name, Rectangle(40, 40, 200, 30), "", None, False, selected, ())


# A button with the name.
def button(name: str) -> Control:
    return Control(Role.BUTTON, name, Rectangle(240, 40, 30, 30), "", None, False, False, ())
