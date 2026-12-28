from abc import abstractmethod

from driver.point import Point
from driver.window_reader import WindowReader


# Reads the app window's state, and tells whether another window covers it at a place.
class AppWindowReader(WindowReader):
    # Whether the system gives the pointer at the point to the app window, because no other window lies over it there.
    @abstractmethod
    def takes_pointer_at(self, point: Point) -> bool:
        pass
