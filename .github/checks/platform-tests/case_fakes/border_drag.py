from collections.abc import Callable

from case_fakes.fault import Fault


# The drag of a border of the simulated app: where the pointer pressed the border, and what moves it by a distance from
# where it was then, or None while no drag lasts.
class BorderDrag:
    # Starts with no drag, and with the planted faults.
    def __init__(self, faults: frozenset[Fault]) -> None:
        self._faults = faults
        self._start = 0.0
        self._move: Callable[[float], None] | None = None

    # Takes a press on the border that move moves, with the pointer at the place from left to right.
    def press(self, start: float, move: Callable[[float], None]) -> None:
        self._start = start
        self._move = move

    # Moves the dragged border as far as the pointer went since the press, unless the fault leaves it.
    def follow(self, place: float) -> None:
        if self._move is not None and Fault.BORDER_DRAG_MOVES_NOTHING not in self._faults:
            self._move(place - self._start)

    # Takes the release of the button, which ends the drag, unless the fault keeps it.
    def release(self) -> None:
        if Fault.BORDER_DRAG_SURVIVES_THE_RELEASE not in self._faults:
            self._move = None

    # Takes the key Escape, which brings the place of the border back and ends the drag. Of the faults, one leaves the
    # border where it is, and one keeps the drag.
    def escape(self) -> None:
        if self._move is None:
            return

        if Fault.ESCAPE_LEAVES_THE_BORDER_WHERE_IT_IS not in self._faults:
            self._move(0)

        if Fault.BORDER_DRAG_SURVIVES_ESCAPE not in self._faults:
            self._move = None
