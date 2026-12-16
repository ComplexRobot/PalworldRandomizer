from dataclasses import dataclass

from driver.point import Point


# An area on the screen, in the coordinates the system's input calls take.
@dataclass(frozen=True)
class Rectangle:
    left: float
    top: float
    width: float
    height: float

    # The middle of the area.
    @property
    def center(self) -> Point:
        return Point(self.left + self.width / 2, self.top + self.height / 2)
