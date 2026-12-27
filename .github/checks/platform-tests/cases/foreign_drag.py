from abc import ABC, abstractmethod

from cases.drag_kind import DragKind
from driver.point import Point
from driver.rectangle import Rectangle


# A drag from a window of another program, which a driver supplies beside its Target.
class ForeignDrag(ABC):
    # Opens the window over a lower corner of the app window, whose area is given, clear of the point, drags the value
    # of the kind out of it, drops it at the point and closes the window. With jump_from, which is clear of the window
    # too, the pointer first goes there, and then to the point in one move, after which it moves no more before the
    # drop. Fails when no drag ends at the point.
    @abstractmethod
    def drop(self, kind: DragKind, value: str, app_window: Rectangle, end: Point,
        jump_from: Point | None = None) -> None:
        pass
