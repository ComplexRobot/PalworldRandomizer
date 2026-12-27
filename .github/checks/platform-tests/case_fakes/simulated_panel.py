from dataclasses import dataclass

from case_fakes.fault import Fault

# The width of the panel at its start.
PANEL_WIDTH = 200


# The panel of the page that a tab of the simulated app opened: whether it is hidden to a strip, and its width while it
# is open.
@dataclass(eq=False)
class SimulatedPanel:
    is_hidden: bool = False
    width: float = PANEL_WIDTH

    # Hides the panel or opens it again, and returns whether it did. The fault leaves a hidden panel hidden. Of the
    # others, one leaves an open panel open, and one opens the panel in half its width.
    def toggle(self, faults: frozenset[Fault], fault: Fault) -> bool:
        if (fault if self.is_hidden else Fault.HIDE_BUTTON_DOES_NOTHING) in faults:
            return False

        self.is_hidden = not self.is_hidden

        if not self.is_hidden and Fault.PANEL_OPENS_IN_ANOTHER_SIZE in faults:
            self.width /= 2

        return True

    # Makes the panel wider by the distance.
    def widen(self, distance: float) -> None:
        self.width += distance
