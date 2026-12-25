from enum import Enum


# What a key chord does in the app.
class ShortcutAction(Enum):
    NEW_TAB = "new tab"
    CLOSE_TAB = "close tab"
    RESTORE_TAB = "restore the last closed tab"
    SELECT_TAB = "select a tab by its number"
    NEXT_TAB = "next tab"
    PREVIOUS_TAB = "previous tab"
    BACK = "back"
    FORWARD = "forward"
    MOVE_WORD_LEFT = "move the caret a word left"
    MOVE_WORD_RIGHT = "move the caret a word right"
