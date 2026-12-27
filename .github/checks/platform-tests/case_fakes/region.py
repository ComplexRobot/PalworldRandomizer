from dataclasses import dataclass

from case_fakes.entry import Entry
from case_fakes.region_kind import RegionKind
from driver.rectangle import Rectangle


# An area of the simulated app's window and what lies there: the tab or Undo item of an entry, a close button, a menu,
# a page or a part of it, or None, the place of the language of a row in the language list, or None, and the name of a
# row in the menu of a tab, of a category or of the button of back or forward, empty elsewhere.
@dataclass(frozen=True)
class Region:
    kind: RegionKind
    area: Rectangle
    item: Entry | None = None
    language: int | None = None
    row: str = ""
