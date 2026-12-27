from collections.abc import Mapping
from enum import Enum
from types import MappingProxyType


# An edge of the window at which a tab docks.
class WindowEdge(Enum):
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"


# The rows in the menu of a tab that dock it at each edge and that bring it back to the middle.
DOCK_ROWS: Mapping[WindowEdge, str] = MappingProxyType({edge: f"Dock {edge.value}" for edge in WindowEdge})
UNDOCK = "Undock"
