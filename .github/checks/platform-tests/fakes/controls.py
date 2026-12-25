from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role

# The title of the app, which its window and its page have, and the place of its window on the fake screen.
APP_TITLE = "Palworld Randomizer"
APP_WINDOW = Rectangle(40, 40, 900, 600)

# An empty text box with the caret in it.
SEARCH_BOX = Control(Role.TEXT_BOX, "Search", Rectangle(300, 100, 400, 30), caret=0)


# The control that holds the app window's content, holding the children.
def content(*children: Control) -> Control:
    return Control(Role.DOCUMENT, APP_TITLE, APP_WINDOW, children=children)


# A tab with the name.
def tab(name: str, selected: bool) -> Control:
    return Control(Role.TAB, name, Rectangle(40, 40, 200, 30), selected=selected)


# A button with the name.
def button(name: str) -> Control:
    return Control(Role.BUTTON, name, Rectangle(240, 40, 30, 30))
