from case_fakes.fault import Fault
from case_fakes.simulated_docks import SimulatedDocks
from case_fakes.simulated_focus import SimulatedFocus
from case_fakes.simulated_layout import PAGES_TOP
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_tabs import SimulatedTabs
from case_fakes.simulated_window import BOUNDS
from cases.geometry import bottom, right
from cases.window_edge import WindowEdge
from driver.point import Point

# How far from an edge of the pages a release still docks the dragged tab there.
EDGE_DEPTH = 96


# Docks a tab of the simulated app and brings it back to the middle, with what both do to its page. Its contents are
# larger while it is docked.
class SimulatedDocking:
    # Notes the docked tabs in the docks, and adds a tab to the others when the middle is empty.
    def __init__(self, focus: SimulatedFocus, tabs: SimulatedTabs, docks: SimulatedDocks,
        faults: frozenset[Fault]) -> None:
        self._focus = focus
        self._tabs = tabs
        self._docks = docks
        self._faults = faults

    # Docks the tab at the edge and leaves the page in use as it is. The matching fault docks no tab.
    def dock(self, tab: SimulatedTab, edge: WindowEdge) -> None:
        if Fault.DOCK_ROW_DOES_NOTHING not in self._faults:
            self._put_at_edge(tab, edge)

        if tab.contents is not None:
            tab.contents.grow()

    # Brings the tab back to the middle and into use, where its contents have their former size. Of the faults, one
    # takes the selection from the contents, one leaves the page in use as it is, and one leaves the contents above
    # their place.
    def undock(self, tab: SimulatedTab) -> None:
        self._docks.undock(tab)

        if tab.contents is not None:
            tab.contents.lose(self._faults, Fault.UNDOCKED_PAGE_LOSES_THE_SELECTED_TEXT)

        if Fault.UNDOCKED_TAB_STAYS_BEHIND not in self._faults:
            self._focus.select(tab)

        if tab.contents is not None:
            tab.contents.shrink(self._faults, Fault.UNDOCKED_TAB_LEAVES_A_GROWN_BOX_ABOVE_ITS_PLACE)

    # Takes the release of a tab dragged over the pages: docks it at the edge near the point, or brings it back to the
    # middle away from the edges. Of the faults, one docks nothing, one docks at the right instead, one takes the focus
    # from the docked page and one leaves a docked tab at its edge.
    def drop(self, tab: SimulatedTab, point: Point) -> None:
        edge = _edge_near(point)

        if edge is None and Fault.RELEASE_OVER_THE_MIDDLE_LEAVES_THE_TAB_DOCKED not in self._faults:
            self.undock(tab)
        elif edge is not None and Fault.RELEASE_AT_AN_EDGE_DOCKS_NOTHING not in self._faults:
            self.dock(tab, WindowEdge.RIGHT if Fault.TAB_DOCKS_AT_THE_OTHER_EDGE in self._faults else edge)

            if Fault.DOCKED_PAGE_LOSES_THE_KEYS in self._faults:
                self._focus.give(None)

    # Puts the tab at the edge. Of the faults, one puts each at the top edge, one takes the text from the page and one
    # scrolls its contents back to their top.
    def _put_at_edge(self, tab: SimulatedTab, edge: WindowEdge) -> None:
        if Fault.DOCKED_PAGE_LOSES_THE_TYPED_TEXT in self._faults:
            tab.lose_text()

        if tab.contents is not None:
            tab.contents.lose(self._faults, Fault.DOCKED_PAGE_LOSES_THE_SCROLL_POSITION)

        self._docks.dock(tab, WindowEdge.TOP if Fault.TAB_DOCKS_AT_THE_TOP in self._faults else edge)
        self._tabs.fill_middle(self._tabs.entries.index(tab) + 1)


# The edge of the pages nearest to the point, or None when each is farther away than EDGE_DEPTH.
def _edge_near(point: Point) -> WindowEdge | None:
    distances = {WindowEdge.LEFT: point.left - BOUNDS.left, WindowEdge.RIGHT: right(BOUNDS) - point.left,
        WindowEdge.TOP: point.top - BOUNDS.top - PAGES_TOP, WindowEdge.BOTTOM: bottom(BOUNDS) - point.top}
    edge = min(distances, key=lambda nearest: distances[nearest])
    return edge if distances[edge] < EDGE_DEPTH else None
