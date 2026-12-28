from enum import Enum, auto


# What lies under a point of the simulated app's window.
class RegionKind(Enum):
    LANGUAGE_BUTTON = auto()
    LANGUAGE_ROW = auto()
    SETTINGS_BUTTON = auto()
    CATEGORY = auto()
    HISTORY_BUTTON = auto()
    MENU_ROW = auto()
    CLOSE_BUTTON = auto()
    TAB = auto()
    UNDO_ITEM = auto()
    PLUS = auto()
    SEARCH_BOX = auto()
    CONTENTS = auto()
    PAGE_BUTTON = auto()
    PANEL_BUTTON = auto()
    LANGUAGE_DROPDOWN = auto()
    DATE_DROPDOWN = auto()
    PAGE = auto()
