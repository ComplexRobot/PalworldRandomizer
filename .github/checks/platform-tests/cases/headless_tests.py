from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction

# The headless tests in PalworldRandomizer.DomRenderer/UI/History/HistoryShortcuts.test.ts of the keys of back and
# forward: with nowhere to go, and with an entry to go to on Windows and Linux and on the Mac.
NOWHERE_TO_GO = "the keys of back and forward keep their default while the history leads nowhere"
CONTROL_HISTORY_TESTS = (
    "Alt and an arrow, the Back and Forward keys and the side buttons go back and forward", NOWHERE_TO_GO)
MAC_HISTORY_TESTS = (
    "Command and a bracket, the Back and Forward keys and the side buttons go back and forward on a Mac", NOWHERE_TO_GO)

# The headless tests in that file and in PalworldRandomizer.DomRenderer/UI/Tabs/TabShortcuts.test.ts that cover the
# app's reaction to each action's keys on Windows and Linux, for a key a browser keeps.
CONTROL_TESTS: dict[ShortcutAction, tuple[str, ...]] = {
    ShortcutAction.NEW_TAB: ("Control keys add, close and bring back tabs",),
    ShortcutAction.CLOSE_TAB: ("Control keys add, close and bring back tabs",),
    ShortcutAction.RESTORE_TAB: ("Control keys add, close and bring back tabs",),
    ShortcutAction.SELECT_TAB: ("Control and a digit select the tab at that place",),
    ShortcutAction.NEXT_TAB: (
        "Control+Tab and Control+Shift+Tab select the next and the previous tab on every system",),
    ShortcutAction.PREVIOUS_TAB: (
        "Control+Tab and Control+Shift+Tab select the next and the previous tab on every system",),
    ShortcutAction.BACK: CONTROL_HISTORY_TESTS,
    ShortcutAction.FORWARD: CONTROL_HISTORY_TESTS,
}

# The same on the Mac.
MAC_TESTS: dict[ShortcutAction, tuple[str, ...]] = {
    ShortcutAction.NEW_TAB: ("Command keys add, close and bring back tabs on a Mac",),
    ShortcutAction.CLOSE_TAB: ("Command keys add, close and bring back tabs on a Mac",),
    ShortcutAction.RESTORE_TAB: ("Command keys add, close and bring back tabs on a Mac",),
    ShortcutAction.SELECT_TAB: ("Command and a digit select the tab at that place on a Mac",),
    ShortcutAction.NEXT_TAB: ("Shift+Command and a bracket select the next and the previous tab on a Mac",),
    ShortcutAction.PREVIOUS_TAB: ("Shift+Command and a bracket select the next and the previous tab on a Mac",),
    ShortcutAction.BACK: MAC_HISTORY_TESTS,
    ShortcutAction.FORWARD: MAC_HISTORY_TESTS,
    ShortcutAction.MOVE_WORD_LEFT: ("the word moves of a Mac keep their default",),
    ShortcutAction.MOVE_WORD_RIGHT: ("the word moves of a Mac keep their default",),
}

# The headless test that covers the Mac's Control keys that stopped working (decision 11).
MAC_CONTROL_TESTS = ("the Control keys of the other systems do nothing on a Mac",)


# The headless tests that cover the app's reaction to the system's keys of the action, or none.
def headless_tests(system: OperatingSystem, action: ShortcutAction) -> tuple[str, ...]:
    return (MAC_TESTS if system == OperatingSystem.MACOS else CONTROL_TESTS).get(action, ())
