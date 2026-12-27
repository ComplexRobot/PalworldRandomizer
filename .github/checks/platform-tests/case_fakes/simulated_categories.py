from case_fakes.fault import Fault
from cases.category_cases import BACK, FORWARD, SETUP

# How many places each button goes through the opened categories, and the fault that keeps it from doing so.
STEPS = {BACK: -1, FORWARD: 1}
IDLE = {BACK: Fault.BACK_LEAVES_THE_CATEGORY, FORWARD: Fault.FORWARD_LEAVES_THE_CATEGORY}


# The categories that the user opened on the Settings page in a tab of the simulated app, in their order, and the place
# of the one that shows, and the button of back or forward with the keys, or None. Of the faults, two act after a click
# on a button that leads to either end: one drops the shortcuts, and one takes the keys from the button.
class SimulatedCategories:
    # Starts with Setup.
    def __init__(self) -> None:
        self._opened = [SETUP]
        self._place = 0
        self._left_over: tuple[str, ...] = ()
        self._drops_shortcuts = False
        self.focused: str | None = None

    # The categories that show: the current one, and under a fault also the one before it.
    @property
    def shown(self) -> tuple[str, ...]:
        return (self._opened[self._place], *self._left_over)

    # Whether the user opened a second category, so that the page has the buttons of back and forward.
    @property
    def has_history(self) -> bool:
        return len(self._opened) > 1

    # Opens the category from the list, in the place of those that lie ahead.
    def open(self, category: str) -> None:
        self.focused = None

        if category != self._opened[self._place]:
            self._place += 1
            self._opened[self._place:] = [category]

    # Takes a click on the button.
    def click(self, button: str, faults: frozenset[Fault]) -> None:
        self._go(button, faults)
        is_at_end = self._place in (0, len(self._opened) - 1)
        self._drops_shortcuts = is_at_end and Fault.HISTORY_BUTTON_DROPS_THE_SHORTCUTS in faults
        self.focused = None if is_at_end and Fault.HISTORY_BUTTON_LOSES_THE_KEYS in faults else button

    # Takes the shortcut that does the same as the button.
    def press_shortcut(self, button: str, faults: frozenset[Fault]) -> None:
        if not self._drops_shortcuts:
            self._go(button, faults)

    # Goes one place in the way of the button and stops at both ends. Of the faults, two make a button do nothing, and
    # one leaves the category of before on the page.
    def _go(self, button: str, faults: frozenset[Fault]) -> None:
        if IDLE[button] in faults:
            return

        before = self._opened[self._place]
        self._place = min(max(self._place + STEPS[button], 0), len(self._opened) - 1)
        self._left_over = (before,) if Fault.CATEGORY_STAYS_BESIDE_THE_NEXT in faults else ()
