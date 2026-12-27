from enum import Enum, auto


# A control of the simulated app that can have the keyboard focus and is no tab. Those in a page are in that of the
# selected tab.
class FocusPlace(Enum):
    SEARCH_BOX = auto()
    # The text box of the contents that a case brought into the page.
    CONTENTS = auto()
    # The button that hides the panel, or the strip of the hidden panel in its place.
    PANEL_BUTTON = auto()
    # The button that opens the menu of the places of the panel.
    MOVE_BUTTON = auto()
    # The border beside the panel of an opened page.
    PANEL_BORDER = auto()
    # The border between two pages.
    PAGE_BORDER = auto()
    PLUS = auto()
    # A row of a menu that a key opened.
    MENU_ROW = auto()
