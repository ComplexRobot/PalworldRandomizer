from dataclasses import dataclass

from case_fakes.entry import Entry
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_tab import SimulatedTab
from driver.rectangle import Rectangle

# The regions in a page, a click on which brings the page into use.
PAGE_KINDS = frozenset({RegionKind.SEARCH_BOX, RegionKind.CONTENTS, RegionKind.PAGE_BUTTON, RegionKind.PANEL_BUTTON,
    RegionKind.PAGE})


# An area of the simulated app's window and what lies there: the tab or Undo item of an entry, a close button, a menu,
# a page or a part of it, or None, the place of the language of a row in the language list, or None, and the name of a
# row in the menu of a tab, of a category, of the button of back or forward or of a dropdown of the dates, empty
# elsewhere.
@dataclass(frozen=True)
class Region:
    kind: RegionKind
    area: Rectangle
    item: Entry | None = None
    language: int | None = None
    name: str = ""

    # The tab whose page the region is a part of, or None outside the pages.
    @property
    def page_tab(self) -> SimulatedTab | None:
        return self.item if self.kind in PAGE_KINDS and isinstance(self.item, SimulatedTab) else None
