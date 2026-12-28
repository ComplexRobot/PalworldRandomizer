from abc import ABC, abstractmethod

from cases.drag_kind import DragKind
from cases.drag_look import NO_LOOK, DragLook
from driver.app_window_reader import AppWindowReader
from driver.clock import Clock
from driver.point import Point
from driver.rectangle import Rectangle
from driver.synchronizer import wait_until

# The seconds in which the system must name the app window as the one at the end of a drag. macOS can fail the first
# question.
REACH_SECONDS = 1


# A drag from a window of another program, which a driver supplies beside its Target.
class ForeignDrag(ABC):
    # Asks the reader whether the app window takes a drop, and waits on the clock.
    def __init__(self, window_reader: AppWindowReader, clock: Clock) -> None:
        self._window_reader = window_reader
        self._clock = clock

    # Opens the window over a lower corner of the app window, whose area is given, clear of the point, drags the value
    # of the kind out of it, drops it at the point and closes the window. With jump_from, which is clear of the window
    # too, the pointer first goes there, and then to the point in one move, after which it moves no more before the
    # drop. With look, the drag ends only after that look, whose points the window leaves clear too. Fails when no drag
    # ends at the point, and when a window over the app takes the drop.
    @abstractmethod
    def drop(self, kind: DragKind, value: str, app_window: Rectangle, end: Point,
        jump_from: Point | None = None, look: DragLook = NO_LOOK) -> None:
        pass

    # Fails the step unless the app window is the one at the point where its drag ended, because the system gives the
    # drop to the window there.
    def _require_app_at(self, step: str, end: Point) -> None:
        wait_until(self._clock, step, "the app window and no other one at the place of the drop",
            lambda: self._window_reader.takes_pointer_at(end), bool, REACH_SECONDS)
