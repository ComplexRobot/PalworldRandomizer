# The edges of an area as several files of the browser checks name them.
from enum import StrEnum


# An edge of the window, of a page or of one of its parts, with the name that the page gives it.
class Edge(StrEnum):
    LEFT = "Left"
    RIGHT = "Right"
    TOP = "Top"
    BOTTOM = "Bottom"
