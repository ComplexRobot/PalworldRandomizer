from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction

# The headless tests in PalworldRandomizer.DomRenderer/UI/Tabs/TabShortcuts.test.ts that cover the app's reaction to
# each action's keys on Windows and Linux, for a key a browser keeps.
CONTROL_TESTS: dict[ShortcutAction, tuple[str, ...]] = {
    ShortcutAction.NEW_TAB: ("Control keys add, close and bring back tabs",),
    ShortcutAction.CLOSE_TAB: ("Control keys add, close and bring back tabs",),
    ShortcutAction.RESTORE_TAB: ("Control keys add, close and bring back tabs",),
    ShortcutAction.SELECT_TAB: ("Control and a digit select the tab at that place",),
    ShortcutAction.NEXT_TAB: (
        "Control+Tab and Control+Shift+Tab select the next and the previous tab on every system",),
    ShortcutAction.PREVIOUS_TAB: (
        "Control+Tab and Control+Shift+Tab select the next and the previous tab on every system",),
    ShortcutAction.BACK: ("the keys of back and forward keep their default while no page has a history",),
    ShortcutAction.FORWARD: ("the keys of back and forward keep their default while no page has a history",),
}

# The same on the Mac.
MAC_TESTS: dict[ShortcutAction, tuple[str, ...]] = {
    ShortcutAction.NEW_TAB: ("Command keys add, close and bring back tabs on a Mac",),
    ShortcutAction.CLOSE_TAB: ("Command keys add, close and bring back tabs on a Mac",),
    ShortcutAction.RESTORE_TAB: ("Command keys add, close and bring back tabs on a Mac",),
    ShortcutAction.SELECT_TAB: ("Command and a digit select the tab at that place on a Mac",),
    ShortcutAction.NEXT_TAB: ("Shift+Command and a bracket select the next and the previous tab on a Mac",),
    ShortcutAction.PREVIOUS_TAB: ("Shift+Command and a bracket select the next and the previous tab on a Mac",),
    ShortcutAction.BACK: ("the keys of back and forward keep their default while no page has a history",),
    ShortcutAction.FORWARD: ("the keys of back and forward keep their default while no page has a history",),
    ShortcutAction.MOVE_WORD_LEFT: ("the word moves of a Mac keep their default",),
    ShortcutAction.MOVE_WORD_RIGHT: ("the word moves of a Mac keep their default",),
}

# The headless test that covers the Mac's Control keys that stopped working (decision 11).
MAC_CONTROL_TESTS = ("the Control keys of the other systems do nothing on a Mac",)


# The headless tests that cover the app's reaction to the system's keys of the action, or none.
def headless_tests(system: OperatingSystem, action: ShortcutAction) -> tuple[str, ...]:
    return (MAC_TESTS if system == OperatingSystem.MACOS else CONTROL_TESTS).get(action, ())
