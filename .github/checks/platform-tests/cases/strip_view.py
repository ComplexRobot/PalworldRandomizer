from dataclasses import dataclass

from cases.entry_kind import EntryKind
from cases.strip_entry import StripEntry
from driver.step_failure import StepFailure

# The mark after the selected tab in the strip's text.
SELECTED_MARK = "*"


# The tab strip's entries in their order, as the driver read them at one moment: the tabs and the Undo items, then
# the plus.
@dataclass(frozen=True, repr=False)
class StripView:
    entries: tuple[StripEntry, ...]

    # The kind of each entry, in order.
    @property
    def kinds(self) -> tuple[EntryKind, ...]:
        return tuple(entry.kind for entry in self.entries)

    # The tabs, in order, without the Undo items and the plus.
    @property
    def tabs(self) -> tuple[StripEntry, ...]:
        return tuple(entry for entry in self.entries if entry.kind == EntryKind.TAB)

    # The Undo items, in order.
    @property
    def undo_items(self) -> tuple[StripEntry, ...]:
        return tuple(entry for entry in self.entries if entry.kind == EntryKind.UNDO_ITEM)

    # The plus, the last entry.
    @property
    def plus(self) -> StripEntry:
        return self.entries[-1]

    # The place of the selected tab among the tabs, counting from 0, or None unless exactly one tab is selected.
    @property
    def selected_index(self) -> int | None:
        selected = [index for index, tab in enumerate(self.tabs) if tab.selected]
        return selected[0] if len(selected) == 1 else None

    # The tab at the place among the tabs, counting from 0. Fails the step when the place lies past the last tab.
    def tab(self, index: int) -> StripEntry:
        if index >= len(self.tabs):
            raise StepFailure(f"find tab {index + 1}", f"at least {index + 1} tabs", f"{self}")

        return self.tabs[index]

    # The kinds in order, the selected tab marked, such as "tab, tab*, Undo item, plus".
    def __repr__(self) -> str:
        return ", ".join(entry.kind.value + (SELECTED_MARK if entry.selected else "") for entry in self.entries)
