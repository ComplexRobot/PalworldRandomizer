from enum import Enum, auto


# What lies under a point of the simulated app's window.
class RegionKind(Enum):
    GRIP = auto()
    WINDOW_BUTTON = auto()
    TRAILING_BUTTON = auto()
    CLOSE_BUTTON = auto()
    TAB = auto()
    UNDO_ITEM = auto()
    PLUS = auto()
    ICON = auto()
    SEARCH_BOX = auto()
    STRIP_SPACE = auto()
    PAGE = auto()
