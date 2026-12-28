from case_fakes.fault import Fault
from case_fakes.key_press import KeyPress
from case_fakes.simulated_keys import ShortcutEntry, simulated_shortcuts
from case_fakes.simulated_parts import SimulatedParts
from cases.category_cases import BACK, FORWARD
from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction


# The shortcuts of the simulated app: finds the one of a key press and runs its action.
class SimulatedShortcuts:
    # Acts on the parts of the app, with the shortcuts of the system. The matching fault leaves the app without any.
    def __init__(self, parts: SimulatedParts, system: OperatingSystem, faults: frozenset[Fault]) -> None:
        self._parts = parts
        self._faults = faults
        self._table = {} if Fault.SHORTCUTS_DO_NOTHING in faults else simulated_shortcuts(system, faults)

    # The shortcut of the key press, or None when it is none.
    def find(self, press: KeyPress) -> ShortcutEntry | None:
        return self._table.get(press)

    # Runs the shortcut and returns whether the app cancels the default action of its key: it does for each shortcut but
    # back and forward, which the cases that read this press while no page has a history.
    def run(self, shortcut: ShortcutEntry) -> bool:
        action, number = shortcut
        self._act(action, number)
        return (action not in (ShortcutAction.BACK, ShortcutAction.FORWARD)
            and Fault.SHORTCUTS_KEEP_THEIR_DEFAULT not in self._faults)

    # Does what the action says, with the number of a tab for the action that selects one.
    def _act(self, action: ShortcutAction, number: int | None) -> None:
        parts = self._parts

        match action:
            case ShortcutAction.NEW_TAB if Fault.EXITS_ON_A_NEW_TAB_KEY in self._faults:
                parts.process.stop()
            case ShortcutAction.NEW_TAB:
                parts.tabs.add(True)
            case ShortcutAction.CLOSE_TAB:
                parts.tabs.close(parts.focus.selected)
            case ShortcutAction.RESTORE_TAB:
                parts.tabs.restore_last()
            case ShortcutAction.SELECT_TAB if number is not None:
                parts.tabs.select_number(number)
            case ShortcutAction.NEXT_TAB:
                parts.tabs.cycle(1)
            case ShortcutAction.PREVIOUS_TAB:
                parts.tabs.cycle(-1)
            case ShortcutAction.BACK | ShortcutAction.FORWARD if Fault.HISTORY_KEY_MOVES_THE_CARET in self._faults:
                parts.focus.selected.move_caret_to_start()
            case ShortcutAction.BACK:
                self._go_through_categories(BACK)
            case ShortcutAction.FORWARD:
                self._go_through_categories(FORWARD)

    # Goes through the opened categories of the page in use as the button of the name does. The matching fault takes the
    # page in the middle instead.
    def _go_through_categories(self, button: str) -> None:
        tab = self._parts.focus.selected

        if Fault.SHORTCUT_GOES_BACK_IN_THE_MIDDLE in self._faults:
            tab = self._parts.tabs.middle or tab

        tab.categories.press_shortcut(button, self._faults)
