from dataclasses import dataclass

from case_fakes.fault import Fault

# The pixels by which one notch of the wheel scrolls the box.
NOTCH_PIXELS = 100

# How far down the box can be scrolled, and by how much less while it is larger.
END = 2800
GROWTH = 80

# The field that each fault takes from the contents, and the value of this field without a text, a selection or a
# scroll position.
LOSSES = {
    Fault.DOCKED_PAGE_LOSES_THE_SCROLL_POSITION: ("down", 0),
    Fault.UNDOCKED_PAGE_LOSES_THE_SELECTED_TEXT: ("selected_length", 0),
    Fault.MOVED_PANEL_LOSES_THE_SCROLL_POSITION: ("down", 0),
    Fault.REOPENED_PANEL_LOSES_THE_SCROLL_POSITION: ("down", 0),
    Fault.SHOWN_PAGE_LOSES_THE_TYPED_TEXT: ("text", ""),
    Fault.SHOWN_PAGE_LOSES_THE_SELECTED_TEXT: ("selected_length", 0),
    Fault.SHOWN_PAGE_LOSES_THE_SCROLL_POSITION: ("down", 0),
    Fault.RESIZED_PAGE_LOSES_THE_TYPED_TEXT: ("text", ""),
    Fault.RESIZED_PAGE_LOSES_THE_SELECTED_TEXT: ("selected_length", 0),
    Fault.RESIZED_PAGE_LOSES_THE_SCROLL_POSITION: ("down", 0),
}


# The contents that a case brought into the page of a tab of the simulated app: whether the box grows with its width,
# whether it is in the panel of the page, the text of the text box, how many characters at its end are selected and how
# far the box is scrolled down. A box that grows keeps in place how far down it was before it grew.
@dataclass(eq=False)
class SimulatedContents:
    name: str
    grows: bool = False
    is_in_panel: bool = False
    text: str = ""
    selected_length: int = 0
    down: int = 0
    place: int = 0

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

    # Scrolls the box down by the notches of the wheel, at most to its end.
    def scroll(self, notches: int) -> None:
        self.down = min(self.down + notches * NOTCH_PIXELS, END)

    # Makes a box that grows larger, which then reaches less far down.
    def grow(self) -> None:
        if self.grows:
            self.place = self.down
            self.down = min(self.down, END - GROWTH)

    # Gives a box that grew its former size and its place, unless the planted fault leaves it above its place.
    def shrink(self, faults: frozenset[Fault], fault: Fault) -> None:
        if self.grows and fault not in faults:
            self.down = self.place

    # Loses what those of the possible faults that are planted take from the contents.
    def lose(self, faults: frozenset[Fault], *possible: Fault) -> None:
        for fault in faults.intersection(possible):
            field, empty = LOSSES[fault]
            setattr(self, field, empty)
