from dataclasses import dataclass

from case_fakes.fault import Fault

# The pixels by which one notch of the wheel scrolls the box.
NOTCH_PIXELS = 100


# The contents that a case brought into the page of a tab of the simulated app: the text of the text box, how many
# characters at its end are selected, how far the box is scrolled down, and whether the text box has the keys while the
# tab is selected.
@dataclass(eq=False)
class SimulatedContents:
    name: str
    text: str = ""
    selected_length: int = 0
    down: int = 0
    focused: bool = False

    # The part of the text that is selected.
    @property
    def selected(self) -> str:
        return self.text[len(self.text) - self.selected_length:]

    # Types the text at the end.
    def type_text(self, text: str) -> None:
        self.text += text
        self.selected_length = 0

    # Selects one more character before the selected ones.
    def select_left(self) -> None:
        self.selected_length = min(self.selected_length + 1, len(self.text))

    # Scrolls the box down by the notches of the wheel.
    def scroll(self, notches: int) -> None:
        self.down += notches * NOTCH_PIXELS

    # Loses what the planted faults take from contents whose panel moved.
    def move(self, faults: frozenset[Fault]) -> None:
        if Fault.MOVED_PANEL_LOSES_THE_SCROLL_POSITION in faults:
            self.down = 0

        if Fault.MOVED_PANEL_LOSES_THE_FOCUS in faults:
            self.focused = False

    # Loses what the planted fault takes from contents whose hidden panel opens again.
    def reopen(self, faults: frozenset[Fault]) -> None:
        if Fault.REOPENED_PANEL_LOSES_THE_SCROLL_POSITION in faults:
            self.down = 0

    # Loses what the planted faults take from contents whose tab is selected again.
    def come_back(self, faults: frozenset[Fault]) -> None:
        if Fault.SHOWN_PAGE_LOSES_THE_TYPED_TEXT in faults:
            self.text = ""

        if Fault.SHOWN_PAGE_LOSES_THE_SELECTED_TEXT in faults:
            self.selected_length = 0

        if Fault.SHOWN_PAGE_LOSES_THE_SCROLL_POSITION in faults:
            self.down = 0

        if Fault.SHOWN_PAGE_LOSES_THE_FOCUS in faults:
            self.focused = False
