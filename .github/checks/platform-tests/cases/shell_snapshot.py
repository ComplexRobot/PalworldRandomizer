from dataclasses import dataclass

from cases.entry_kind import EntryKind
from cases.strip_view import SELECTED_MARK


# What a shortcut can change, read at one moment: the strip's entry kinds, the selected tab's place among the tabs and
# the search box of the selected tab's page with its caret.
@dataclass(frozen=True, repr=False)
class ShellSnapshot:
    kinds: tuple[EntryKind, ...]
    selected_index: int | None
    search_value: str
    caret: int | None

    # The snapshot in words, such as "tab, tab*, plus; search box 'two' caret 3".
    def __repr__(self) -> str:
        tab_places = iter(range(len(self.kinds)))
        entries = ", ".join(kind.value + (SELECTED_MARK if kind == EntryKind.TAB
            and next(tab_places) == self.selected_index else "") for kind in self.kinds)
        return f"{entries}; search box {self.search_value!r} caret {self.caret}"
