from cases.inert_shortcut import InertShortcut
from cases.operating_system import OperatingSystem
from cases.shortcut import Shortcut
from cases.shortcut_action import ShortcutAction
from driver.key import Key

# The tab numbers that a key with a digit selects.
TAB_NUMBERS = range(1, 10)

# The actions whose keys take Command on the Mac, where Control does nothing for them, and Control on the other systems.
TAB_MODIFIER_ACTIONS = frozenset({ShortcutAction.NEW_TAB, ShortcutAction.CLOSE_TAB, ShortcutAction.RESTORE_TAB,
    ShortcutAction.SELECT_TAB})

# The modifier of the actions of TAB_MODIFIER_ACTIONS on each system.
TAB_MODIFIERS = {OperatingSystem.WINDOWS: Key.CONTROL, OperatingSystem.LINUX: Key.CONTROL,
    OperatingSystem.MACOS: Key.COMMAND}

# The keys that mark the whole text of a text box, copy a marked text and paste it, beside the modifier of the tabs.
MARK_ALL, COPY, PASTE = "a", "c", "v"

# The key with which, beside the modifier of the tabs, every browser loads the page again.
RELOAD_KEY = "r"

# The shortcuts every system shares: next and previous tab on Control+Tab and Control+Shift+Tab.
SHARED_SHORTCUTS = (Shortcut((Key.CONTROL, Key.TAB), ShortcutAction.NEXT_TAB),
    Shortcut((Key.CONTROL, Key.SHIFT, Key.TAB), ShortcutAction.PREVIOUS_TAB))

# Back and forward on Alt+Left and Alt+Right, the keys of Windows and Linux.
ALT_HISTORY_SHORTCUTS = (Shortcut((Key.ALT, Key.LEFT), ShortcutAction.BACK),
    Shortcut((Key.ALT, Key.RIGHT), ShortcutAction.FORWARD))

# The shortcuts that not every system has: on the Mac Shift+Command+] and [ for the next and the previous tab, back and
# forward on Command+[ and ] and Option+Left and Right moving by a word, and on Windows and Linux ALT_HISTORY_SHORTCUTS.
SYSTEM_SHORTCUTS = {
    OperatingSystem.MACOS: (Shortcut((Key.SHIFT, Key.COMMAND, "]"), ShortcutAction.NEXT_TAB),
        Shortcut((Key.SHIFT, Key.COMMAND, "["), ShortcutAction.PREVIOUS_TAB),
        Shortcut((Key.COMMAND, "["), ShortcutAction.BACK), Shortcut((Key.COMMAND, "]"), ShortcutAction.FORWARD),
        Shortcut((Key.ALT, Key.LEFT), ShortcutAction.MOVE_WORD_LEFT),
        Shortcut((Key.ALT, Key.RIGHT), ShortcutAction.MOVE_WORD_RIGHT)),
    OperatingSystem.WINDOWS: ALT_HISTORY_SHORTCUTS,
    OperatingSystem.LINUX: ALT_HISTORY_SHORTCUTS,
}


# Every shortcut of the system, the same in the desktop app and in each browser that a test drives.
def shortcuts(system: OperatingSystem) -> tuple[Shortcut, ...]:
    modifier = TAB_MODIFIERS[system]
    tab_shortcuts = (Shortcut((modifier, "t"), ShortcutAction.NEW_TAB),
        Shortcut((modifier, "w"), ShortcutAction.CLOSE_TAB),
        Shortcut((modifier, Key.SHIFT, "t"), ShortcutAction.RESTORE_TAB),
        *(Shortcut((modifier, str(number)), ShortcutAction.SELECT_TAB, number) for number in TAB_NUMBERS))
    return tab_shortcuts + SHARED_SHORTCUTS + SYSTEM_SHORTCUTS[system]


# The shortcut of the action on the system, the first when it has several, such as Command+T for a new tab on the Mac.
def shortcut_for(system: OperatingSystem, action: ShortcutAction) -> Shortcut:
    return next(shortcut for shortcut in shortcuts(system) if shortcut.action == action)


# The chords that must do nothing on the system: on the Mac, Control in the place of Command for the actions of
# TAB_MODIFIER_ACTIONS. None elsewhere.
def inert_shortcuts(system: OperatingSystem) -> tuple[InertShortcut, ...]:
    return tuple(InertShortcut.on_control(shortcut) for shortcut in shortcuts(system)
        if shortcut.action in TAB_MODIFIER_ACTIONS and Key.COMMAND in shortcut.chord)
