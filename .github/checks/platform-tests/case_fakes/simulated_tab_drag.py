from case_fakes.entry import Entry
from case_fakes.fault import Fault
from case_fakes.region import Region
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_undo_item import SimulatedUndoItem
from driver.point import Point

# How far the pointer goes from its press before the drag begins.
DRAG_THRESHOLD = 4


# The drag of a tab of the simulated app: the pressed tab, or None while no press lasts, where the pointer pressed it,
# its place among the entries of the strip before the drag, and whether the drag has begun.
class SimulatedTabDrag:
    # Starts with no drag, and with the planted faults.
    def __init__(self, faults: frozenset[Fault]) -> None:
        self._faults = faults
        self._tab: SimulatedTab | None = None
        self._start = Point(0, 0)
        self._place = 0
        self._has_begun = False

    # The dragged tab, or None before the drag has begun.
    @property
    def tab(self) -> SimulatedTab | None:
        return self._tab if self._has_begun else None

    # Takes a press on the tab at the place among the entries, with the pointer at the point.
    def press(self, tab: SimulatedTab, place: int, point: Point) -> None:
        self._tab = tab
        self._start = point
        self._place = place
        self._has_begun = False

    # Takes a move of the pointer to the point, which begins the drag of a pressed tab once it is far enough.
    def follow(self, point: Point) -> None:
        moved = abs(point.left - self._start.left) + abs(point.top - self._start.top)
        self._has_begun = self._has_begun or (self._tab is not None and moved > DRAG_THRESHOLD)

    # Gives the dragged tab its place among the entries from before the drag again, unless the fault is planted.
    def put_back(self, entries: list[Entry]) -> None:
        if self.tab is not None and Fault.DRAG_OVER_THE_PAGES_LEAVES_THE_TAB_MOVED not in self._faults:
            entries.remove(self.tab)
            entries.insert(self._place, self.tab)

    # Moves the dragged tab before or after the entry of the region, by the half of it the point is in, or to the last
    # place when that entry is the plus. Leaves the entries as they are without a region.
    def move(self, entries: list[Entry], region: Region | None, point: Point) -> None:
        if self.tab is None or region is None or region.item is self.tab:
            return

        entries.remove(self.tab)

        if region.kind == RegionKind.PLUS or not isinstance(region.item, SimulatedTab | SimulatedUndoItem):
            entries.append(self.tab)
            return

        index = entries.index(region.item)
        after = point.left >= region.area.center.left
        entries.insert(index + 1 if after else index, self.tab)

    # Takes the release of the button, which ends the drag.
    def release(self) -> None:
        self._tab = None
        self._has_begun = False
