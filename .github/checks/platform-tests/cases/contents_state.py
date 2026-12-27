from dataclasses import dataclass


# The state of contents that a case brought into the page.
@dataclass(frozen=True)
class ContentsState:
    # Whether the text box shows, which it does not while its page or its part of the page is hidden.
    shown: bool
    # The text in the text box, and the part of it that is selected.
    text: str
    selected: str
    # The pixels by which the box around the text box is scrolled to the right and down.
    right: float
    down: float
    # The label of the element of the page with the focus, or the name of its tag when it has no label.
    focused: str
