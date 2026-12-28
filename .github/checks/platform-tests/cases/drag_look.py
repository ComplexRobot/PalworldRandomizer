from collections.abc import Callable
from dataclasses import dataclass

from driver.point import Point


# A look at the app while the pointer of a drag rests at its end, before the drop.
@dataclass(frozen=True)
class DragLook:
    # The points that the window of the drag has to leave clear.
    points: frozenset[Point]
    # Waits until the app shows what it should, and fails the step when it does not.
    check: Callable[[], None]


# The look of a drag at which the test looks at nothing.
NO_LOOK = DragLook(frozenset(), lambda: None)
