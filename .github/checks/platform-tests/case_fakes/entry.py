from collections.abc import Sequence

from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_undo_item import SimulatedUndoItem

# An entry of the strip of the simulated app before the plus.
type Entry = SimulatedTab | SimulatedUndoItem


# The open tabs among the entries, in the order of the strip.
def open_tabs(entries: Sequence[Entry]) -> list[SimulatedTab]:
    return [entry for entry in entries if isinstance(entry, SimulatedTab)]
