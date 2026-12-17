from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction

# The headless tests in .github/checks/shell-tests/ShellInputHandlerTests.cs that cover the app's reaction to each
# action's keys on Windows and Linux, for a key a browser keeps.
CONTROL_TESTS: dict[ShortcutAction, tuple[str, ...]] = {
    ShortcutAction.NEW_TAB: ("CtrlTAddsATab",),
    ShortcutAction.CLOSE_TAB: ("CtrlWClosesTheSelectedTabAndCtrlShiftTBringsItBack",),
    ShortcutAction.RESTORE_TAB: ("CtrlWClosesTheSelectedTabAndCtrlShiftTBringsItBack",),
    ShortcutAction.SELECT_TAB: ("CtrlAndADigitSelectTheTabOfThatNumber",),
    ShortcutAction.NEXT_TAB: ("CtrlTabAndCtrlShiftTabSelectTheNextAndThePreviousTab",),
    ShortcutAction.PREVIOUS_TAB: ("CtrlTabAndCtrlShiftTabSelectTheNextAndThePreviousTab",),
    ShortcutAction.BACK: ("BackKeysMoveTheCurrentEntry", "BackKeysWithNoHistoryReachTheFocusedSearchBoxUnhandled"),
    ShortcutAction.FORWARD: ("BackKeysMoveTheCurrentEntry", "BackKeysWithNoHistoryReachTheFocusedSearchBoxUnhandled"),
}

# The same on the Mac.
MAC_TESTS: dict[ShortcutAction, tuple[str, ...]] = {
    ShortcutAction.NEW_TAB: ("MacCommandKeysAddCloseAndRestoreTabs",),
    ShortcutAction.CLOSE_TAB: ("MacCommandKeysAddCloseAndRestoreTabs",),
    ShortcutAction.RESTORE_TAB: ("MacCommandKeysAddCloseAndRestoreTabs",),
    ShortcutAction.SELECT_TAB: ("MacCommandAndADigitSelectTheTabOfThatNumber",),
    ShortcutAction.NEXT_TAB: ("MacCyclingKeysSelectTheNextAndThePreviousTab",),
    ShortcutAction.PREVIOUS_TAB: ("MacCyclingKeysSelectTheNextAndThePreviousTab",),
    ShortcutAction.BACK: ("MacBackKeysMoveTheCurrentEntry",),
    ShortcutAction.FORWARD: ("MacBackKeysMoveTheCurrentEntry",),
    ShortcutAction.MOVE_WORD_LEFT: ("MacOptionArrowsReachTheFocusedSearchBoxUnhandled",),
    ShortcutAction.MOVE_WORD_RIGHT: ("MacOptionArrowsReachTheFocusedSearchBoxUnhandled",),
}

# The headless test that covers the Mac's Control keys that stopped working (decision 11).
MAC_CONTROL_TESTS = ("MacControlKeysLeaveTheTabsAlone",)


# The headless tests that cover the app's reaction to the system's keys of the action, or none.
def headless_tests(system: OperatingSystem, action: ShortcutAction) -> tuple[str, ...]:
    return (MAC_TESTS if system == OperatingSystem.MACOS else CONTROL_TESTS).get(action, ())
