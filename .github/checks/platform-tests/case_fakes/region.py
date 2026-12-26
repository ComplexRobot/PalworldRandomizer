from dataclasses import dataclass

from case_fakes.entry import Entry
from case_fakes.region_kind import RegionKind
from driver.rectangle import Rectangle


# An area of the simulated app's window and what lies there: the tab or Undo item of an entry, a close button or a
# menu, or None, and the place of the language of a row in the language list, or None.
@dataclass(frozen=True)
class Region:
    kind: RegionKind
    area: Rectangle
    item: Entry | None = None
    language: int | None = None
