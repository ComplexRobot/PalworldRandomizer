from enum import Enum


# The kinds of entry in the tab strip.
class EntryKind(Enum):
    TAB = "tab"
    UNDO_ITEM = "Undo item"
    PLUS = "plus"
