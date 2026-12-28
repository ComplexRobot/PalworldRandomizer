from case_fakes.fault import Fault
from case_fakes.simulated_docking import SimulatedDocking
from case_fakes.simulated_menu import SimulatedMenu
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_tabs import SimulatedTabs
from cases.tab_cases import MOVE_RIGHT
from cases.window_edge import DOCK_ROWS, UNDOCK
from driver.point import Point


# The menu of a tab of the simulated app: opens and closes it, and does what its rows say.
class SimulatedTabMenu:
    # Starts closed, with None in the place of the open menu.
    def __init__(self, tabs: SimulatedTabs, docking: SimulatedDocking, faults: frozenset[Fault]) -> None:
        self._tabs = tabs
        self._docking = docking
        self._faults = faults
        self.opened: SimulatedMenu | None = None

    # Opens the menu of the tab at the point.
    def open(self, tab: SimulatedTab, point: Point) -> None:
        self.opened = SimulatedMenu(tab, point)

    # Closes the menu, if it is open.
    def close(self) -> None:
        self.opened = None

    # Picks the row of the name in the menu of the tab: it moves the tab to the right, docks it or brings it back to the
    # middle. The matching fault moves nothing.
    def pick(self, name: str, tab: SimulatedTab) -> None:
        edge = next((edge for edge, row in DOCK_ROWS.items() if row == name), None)

        if edge is not None:
            self._docking.dock(tab, edge)
        elif name == UNDOCK:
            self._docking.undock(tab)
        elif name == MOVE_RIGHT and Fault.MENU_MOVES_NOTHING not in self._faults:
            self._tabs.move_right(tab)
