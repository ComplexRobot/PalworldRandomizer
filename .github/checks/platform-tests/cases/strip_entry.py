from dataclasses import dataclass

from cases.entry_kind import EntryKind
from driver.control import Control
from driver.rectangle import Rectangle


# One entry of the tab strip as the driver read it: a tab, an Undo item or the plus, with its live control.
@dataclass(frozen=True)
class StripEntry:
    kind: EntryKind
    control: Control

    # Where the entry is on the screen.
    @property
    def bounds(self) -> Rectangle:
        return self.control.bounds

    # Whether the entry is the selected tab.
    @property
    def selected(self) -> bool:
        return self.kind == EntryKind.TAB and self.control.selected
