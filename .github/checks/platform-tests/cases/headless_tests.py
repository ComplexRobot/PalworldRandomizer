from cases.operating_system import OperatingSystem
from cases.shortcut import Shortcut
from cases.shortcut_action import ShortcutAction
from driver.key import Key

# The headless tests in PalworldRandomizer.DomRenderer/UI/History/HistoryShortcuts.test.tsx of the keys of back and
# forward: with nowhere to go, and with an entry to go to on Windows and Linux and on the Mac.
NOWHERE_TO_GO = "the keys of back and forward keep their default while the history leads nowhere"
CONTROL_HISTORY_TESTS = (
    "Alt and an arrow, the Back and Forward keys and the side buttons go back and forward", NOWHERE_TO_GO)
MAC_HISTORY_TESTS = (
    "Command and a bracket, the Back and Forward keys and the side buttons go back and forward on a Mac", NOWHERE_TO_GO)

# The headless tests in PalworldRandomizer.DomRenderer/UI/Tabs/TabShortcuts.test.tsx of the keys of the tabs on Windows
# and Linux and on the Mac, and of the keys for the next and the previous tab that every system shares.
CONTROL_TAB_TESTS = ("Control keys add, close and bring back tabs",)
MAC_TAB_TESTS = ("Command keys add, close and bring back tabs on a Mac",)
CYCLING_TESTS = ("Control+Tab and Control+Shift+Tab select the next and the previous tab on every system",)
MAC_CYCLING_TESTS = ("Shift+Command and a bracket select the next and the previous tab on a Mac",)
WORD_TESTS = ("the word moves of a Mac keep their default",)

# The headless tests that cover the app's reaction to each action's keys on Windows and Linux, for a key a browser
# keeps. CYCLING_TESTS cover the keys with Tab.
CONTROL_TESTS: dict[ShortcutAction, tuple[str, ...]] = {
    ShortcutAction.NEW_TAB: CONTROL_TAB_TESTS,
    ShortcutAction.CLOSE_TAB: CONTROL_TAB_TESTS,
    ShortcutAction.RESTORE_TAB: CONTROL_TAB_TESTS,
    ShortcutAction.SELECT_TAB: ("Control and a digit select the tab at that place",),
    ShortcutAction.BACK: CONTROL_HISTORY_TESTS,
    ShortcutAction.FORWARD: CONTROL_HISTORY_TESTS,
}

# The same on the Mac.
MAC_TESTS: dict[ShortcutAction, tuple[str, ...]] = {
    ShortcutAction.NEW_TAB: MAC_TAB_TESTS,
    ShortcutAction.CLOSE_TAB: MAC_TAB_TESTS,
    ShortcutAction.RESTORE_TAB: MAC_TAB_TESTS,
    ShortcutAction.SELECT_TAB: ("Command and a digit select the tab at that place on a Mac",),
    ShortcutAction.NEXT_TAB: MAC_CYCLING_TESTS,
    ShortcutAction.PREVIOUS_TAB: MAC_CYCLING_TESTS,
    ShortcutAction.BACK: MAC_HISTORY_TESTS,
    ShortcutAction.FORWARD: MAC_HISTORY_TESTS,
    ShortcutAction.MOVE_WORD_LEFT: WORD_TESTS,
    ShortcutAction.MOVE_WORD_RIGHT: WORD_TESTS,
}

# The headless test that covers the Mac's Control keys that do nothing there.
MAC_CONTROL_TESTS = ("the Control keys of the other systems do nothing on a Mac",)


# The headless tests that cover the app's reaction to the shortcut of the system.
def headless_tests(system: OperatingSystem, shortcut: Shortcut) -> tuple[str, ...]:
    if Key.TAB in shortcut.chord:
        return CYCLING_TESTS

    return (MAC_TESTS if system == OperatingSystem.MACOS else CONTROL_TESTS)[shortcut.action]
