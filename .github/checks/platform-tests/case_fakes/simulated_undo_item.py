from dataclasses import dataclass

from case_fakes.simulated_tab import SimulatedTab


# The Undo item that a closed tab of the simulated app leaves in its place, holding the tab it brings back.
@dataclass(eq=False)
class SimulatedUndoItem:
    tab: SimulatedTab
