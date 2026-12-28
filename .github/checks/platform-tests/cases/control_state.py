from dataclasses import dataclass

from driver.point import Point


# The state of the controls of a name that the page of the app shows. Without exactly one, every member about a single
# control is empty, false or 0.
@dataclass(frozen=True)
class ControlState:
    # How many controls of the name show.
    count: int
    # The text in a text box, the choice in a dropdown, On or Off for a switch or an option, or empty for a button.
    value: str
    # The text that is selected in the page or in its text box with the keys.
    selected: str
    disabled: bool
    focused: bool
    # Whether the whole control shows, so that a click lands on it.
    reachable: bool
    # The place of the control in the window of the page and the width of that window, in CSS pixels.
    left: float
    top: float
    width: float
    height: float
    page_width: float

    # The middle of the control in the window of the page.
    @property
    def center(self) -> Point:
        return Point(self.left + self.width / 2, self.top + self.height / 2)
