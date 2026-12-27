from case_fakes.fault import Fault


# The place of the panel of an open page of the simulated app: whether it stands at the right side of the page, and the
# drag of its header.
class SimulatedPanelMove:
    # Starts at the left side, with no drag. The faults change what a drag does.
    def __init__(self, faults: frozenset[Fault]) -> None:
        self._faults = faults
        self.is_right = False
        self._held = False
        self._goes_right: bool | None = None

    # Takes a press on the header.
    def press(self) -> None:
        self._held = True

    # Takes a move of the pointer to the right or the left half of the page, which aims a drag there.
    def move(self, is_right: bool) -> None:
        if self._held:
            self._goes_right = is_right

    # Takes the release, which moves the dragged panel.
    def release(self) -> None:
        if self._goes_right is not None and Fault.PANEL_DRAG_MOVES_NOTHING not in self._faults:
            self.is_right = self._goes_right

        self._end()

    # Takes the key Escape, which ends the drag.
    def escape(self) -> None:
        if Fault.ESCAPE_LEAVES_THE_DRAG_OF_A_PANEL not in self._faults:
            self._end()

    # Ends the drag.
    def _end(self) -> None:
        self._held = False
        self._goes_right = None
