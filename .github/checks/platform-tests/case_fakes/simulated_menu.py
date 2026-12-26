from dataclasses import dataclass

from case_fakes.simulated_tab import SimulatedTab
from driver.point import Point


# The open menu of a tab of the simulated app: the tab and the point at which the menu opened.
@dataclass(frozen=True)
class SimulatedMenu:
    tab: SimulatedTab
    place: Point
