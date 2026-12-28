from case_fakes.fault import Fault
from case_fakes.key_press import KeyPress
from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction
from driver.key import Key

type ShortcutEntry = tuple[ShortcutAction, int | None]

# The keys that change what another key does.
MODIFIERS = frozenset({Key.CONTROL, Key.SHIFT, Key.ALT, Key.COMMAND})


# The simulated app's own table of the keys that it acts on, written apart from the cases' table in cases.shortcuts, so
# that a mistake in either shows as a failed test: each key press, to the action and the tab number of a digit.
def simulated_shortcuts(system: OperatingSystem, faults: frozenset[Fault]) -> dict[KeyPress, ShortcutEntry]:
    mac = system == OperatingSystem.MACOS
    tab_modifiers = [Key.COMMAND] if mac else [Key.CONTROL]

    if mac and Fault.MAC_TAKES_CONTROL_FOR_COMMAND in faults:
        tab_modifiers.append(Key.CONTROL)

    table: dict[KeyPress, ShortcutEntry] = {
        (frozenset({Key.CONTROL}), Key.TAB): (ShortcutAction.NEXT_TAB, None),
        (frozenset({Key.CONTROL, Key.SHIFT}), Key.TAB): (ShortcutAction.PREVIOUS_TAB, None),
    }

    for modifier in tab_modifiers:
        table[(frozenset({modifier}), "t")] = (ShortcutAction.NEW_TAB, None)
        table[(frozenset({modifier}), "w")] = (ShortcutAction.CLOSE_TAB, None)
        table[(frozenset({modifier, Key.SHIFT}), "t")] = (ShortcutAction.RESTORE_TAB, None)
        table.update({(frozenset({modifier}), str(number)): (ShortcutAction.SELECT_TAB, number)
            for number in range(1, 10)})

    if mac:
        table[(frozenset({Key.SHIFT, Key.COMMAND}), "]")] = (ShortcutAction.NEXT_TAB, None)
        table[(frozenset({Key.SHIFT, Key.COMMAND}), "[")] = (ShortcutAction.PREVIOUS_TAB, None)
        table[(frozenset({Key.COMMAND}), "[")] = (ShortcutAction.BACK, None)
        table[(frozenset({Key.COMMAND}), "]")] = (ShortcutAction.FORWARD, None)
    else:
        table[(frozenset({Key.ALT}), Key.LEFT)] = (ShortcutAction.BACK, None)
        table[(frozenset({Key.ALT}), Key.RIGHT)] = (ShortcutAction.FORWARD, None)

    return table
