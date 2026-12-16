from dataclasses import dataclass

from case_fakes.region_kind import RegionKind
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_undo_item import SimulatedUndoItem
from cases.window_button import WindowButton
from driver.rectangle import Rectangle


# An area of the simulated app's window and what lies there: the tab or Undo item of an entry or a close button, the
# window button, or None.
@dataclass(frozen=True)
class Region:
    kind: RegionKind
    area: Rectangle
    item: SimulatedTab | SimulatedUndoItem | WindowButton | None = None
