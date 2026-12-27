from collections.abc import Mapping, Sequence

from case_fakes.simulated_tab import SimulatedTab
from cases.geometry import bottom, right
from cases.window_edge import WindowEdge
from driver.rectangle import Rectangle

# The part of the width or the height of the pages that a tab takes when it docks.
DOCKED_SHARE = 1 / 3


# Which tabs of the simulated app are docked, at which edge and in which size, and the order in which its tabs were last
# in use. A docked tab that closed keeps its edge and its size, so that it comes back to its place.
class SimulatedDocks:
    # Starts with the first tab of the app in use and no docked tab.
    def __init__(self, first: SimulatedTab) -> None:
        self._edges: dict[SimulatedTab, WindowEdge] = {}
        self._shares: dict[SimulatedTab, float] = {}
        self._used = [first]

    # Notes the new tab as the one that was in use before the tab in use.
    def add(self, tab: SimulatedTab) -> None:
        self._used.insert(-1, tab)

    # Notes that the tab is in use now.
    def use(self, tab: SimulatedTab) -> None:
        self._used = [*(used for used in self._used if used is not tab), tab]

    # The edge at which the tab is docked, which its mark in the strip tells, or None while it is not docked.
    def edge_of(self, tab: SimulatedTab) -> WindowEdge | None:
        return self._edges.get(tab)

    # Docks the tab at the edge, outside the tabs that are docked already.
    def dock(self, tab: SimulatedTab, edge: WindowEdge) -> None:
        self.undock(tab)
        self._edges[tab] = edge

    # Brings the tab back to the middle.
    def undock(self, tab: SimulatedTab) -> None:
        self._edges.pop(tab, None)
        self._shares.pop(tab, None)

    # Gives the docked tab the share of the width or the height that the tabs docked after it leave.
    def set_share(self, tab: SimulatedTab, share: float) -> None:
        self._shares[tab] = share

    # The tab whose page the middle shows: of the open tabs that are not docked, the one last in use. None when every
    # open tab is docked.
    def middle(self, open_tabs: Sequence[SimulatedTab]) -> SimulatedTab | None:
        return next((tab for tab in reversed(self._used) if tab in open_tabs and tab not in self._edges), None)

    # Whether the page of the tab shows, one of the open tabs.
    def shows(self, tab: SimulatedTab, open_tabs: Sequence[SimulatedTab]) -> bool:
        return tab in open_tabs and (tab in self._edges or tab is self.middle(open_tabs))

    # The place of the page of each open tab that shows, when the pages together fill the area.
    def places(self, area: Rectangle, open_tabs: Sequence[SimulatedTab]) -> Mapping[SimulatedTab, Rectangle]:
        places = {}
        rest = area

        for tab, edge in reversed(self._edges.items()):
            if tab in open_tabs:
                places[tab], rest = _divided(rest, edge, self._shares.get(tab, DOCKED_SHARE))

        middle = self.middle(open_tabs)
        return places if middle is None else {**places, middle: rest}


# The place at the edge of the area that a docked tab of the share takes, and the rest of the area.
def _divided(area: Rectangle, edge: WindowEdge, share: float) -> tuple[Rectangle, Rectangle]:
    width, height = area.width * share, area.height * share
    rest_width, rest_height = area.width - width, area.height - height

    match edge:
        case WindowEdge.LEFT:
            return (Rectangle(area.left, area.top, width, area.height),
                Rectangle(area.left + width, area.top, rest_width, area.height))
        case WindowEdge.RIGHT:
            return (Rectangle(right(area) - width, area.top, width, area.height),
                Rectangle(area.left, area.top, rest_width, area.height))
        case WindowEdge.TOP:
            return (Rectangle(area.left, area.top, area.width, height),
                Rectangle(area.left, area.top + height, area.width, rest_height))
        case WindowEdge.BOTTOM:
            return (Rectangle(area.left, bottom(area) - height, area.width, height),
                Rectangle(area.left, area.top, area.width, rest_height))
