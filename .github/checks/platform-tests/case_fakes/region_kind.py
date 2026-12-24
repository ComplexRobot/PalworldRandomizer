from enum import Enum, auto


# What lies under a point of the simulated app's window.
class RegionKind(Enum):
    TRAILING_BUTTON = auto()
    CLOSE_BUTTON = auto()
    TAB = auto()
    UNDO_ITEM = auto()
    PLUS = auto()
    SEARCH_BOX = auto()
    PAGE = auto()
