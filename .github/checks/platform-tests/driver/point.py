from dataclasses import dataclass


# A place on the screen, in the coordinates the system's input calls take, measured from the top left corner.
@dataclass(frozen=True)
class Point:
    left: float
    top: float
