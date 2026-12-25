from dataclasses import dataclass

from cases.entry_kind import EntryKind
from cases.geometry import union
from driver.control import Control
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure


# One entry of the tab strip as the driver read it: a tab, an Undo item or the plus, with its live control. A tab also
# has its close button, or None when the driver read no button right after the tab.
@dataclass(frozen=True)
class StripEntry:
    kind: EntryKind
    control: Control
    close_button: Control | None = None

    # Where the entry is on the screen, a tab together with its close button.
    @property
    def bounds(self) -> Rectangle:
        if self.close_button is None:
            return self.control.bounds

        return union(self.control.bounds, self.close_button.bounds)

    # The close button of the tab. Fails the step when the driver read none.
    def require_close_button(self) -> Control:
        if self.close_button is None:
            raise StepFailure("find the close button of a tab", "a button right after the tab", "none")

        return self.close_button

    # Whether the entry is the selected tab.
    @property
    def selected(self) -> bool:
        return self.kind == EntryKind.TAB and self.control.selected
