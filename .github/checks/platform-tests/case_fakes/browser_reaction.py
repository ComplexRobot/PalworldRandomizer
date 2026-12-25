from enum import Enum, auto


# What the simulated browser does with a chord.
class BrowserReaction(Enum):
    # Opens a browser tab of its own, which takes the focus from the page.
    OPEN_TAB = auto()
    # Closes the page's browser tab, which it can bring back, and shows another tab, which takes the focus.
    CLOSE_TAB = auto()
    # Brings back its own closed tab when it has one, which takes the focus; else the chord goes to the page.
    RESTORE_TAB = auto()
    # Shows its other tab, which takes the focus from the page.
    SWITCH_TAB = auto()
    # Passes the chord to the page, and shows its other tab when the page did not cancel the key.
    SWITCH_TAB_UNLESS_CANCELED = auto()
    # Keeps the chord with nothing to show, as a key that selects the tab that is already selected.
    KEEP = auto()
    # Loads the page again, which keeps the focus.
    RELOAD = auto()
