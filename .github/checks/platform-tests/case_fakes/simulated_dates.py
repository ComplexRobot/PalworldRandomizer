from __future__ import annotations

from case_fakes.fault import Fault
from cases.date_cases import (CHOSEN_ORDER, EXAMPLE_LABEL, EXAMPLES, FIRST_FORMAT, FIRST_NAME, FIRST_ORDER,
    FORMAT_LABEL, NAME_LABEL, ORDER_LABEL, WARNING)
from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role

# The orders of dates as the dropdown lists them.
ORDERS = (FIRST_ORDER, CHOSEN_ORDER)

# The text boxes in the order in which the Tab key goes through them.
TEXT_BOXES = (EXAMPLE_LABEL, FORMAT_LABEL, NAME_LABEL)

# The character that the simulated app refuses in a date format.
REFUSED = ":"

# The size of each control, how far the top of one lies below that of the one before, and the size of the warning.
WIDTH = 200
HEIGHT = 30
DISTANCE = 40
WARNING_SIZE = 24


# The dates on the Settings page of the simulated app: the chosen order, the one that its open dropdown marks, or None
# while it is closed, the text of the date format, the one at the last press of Enter, and the label of the text box
# with the keys, or None. The app shows the name of a file only in the first format.
class SimulatedDates:
    # Starts with the first order and the first format, without the keys. The faults change what the dates do.
    def __init__(self, faults: frozenset[Fault]) -> None:
        self._faults = faults
        self._format = FIRST_FORMAT
        self._entered_format = FIRST_FORMAT
        self._is_all_marked = False
        self.order = FIRST_ORDER
        self.marked_order: str | None = None
        self.focused: str | None = None

    # The dates after the app started again. They keep the order alone, but one fault forgets it, and one keeps a date
    # format that is not good once the user pressed Enter.
    def restarted(self) -> SimulatedDates:
        dates = SimulatedDates(self._faults)

        if Fault.RELOAD_FORGETS_THE_DATE_ORDER not in self._faults:
            dates.order = self.order

        if Fault.RELOAD_KEEPS_A_BAD_DATE_FORMAT in self._faults:
            dates._format = self._entered_format

        return dates

    # Opens the dropdown with the mark on the chosen order.
    def open_dropdown(self) -> None:
        self.focused = None
        self.marked_order = self.order

    # Marks the first order of the open dropdown whose name starts with the letter.
    def mark(self, letter: str) -> None:
        self.marked_order = next((order for order in ORDERS if order.lower().startswith(letter)), self.marked_order)

    # Takes the Enter key: chooses the marked order of the open dropdown and closes it, and takes the date format.
    def press_enter(self) -> None:
        self.order = self.marked_order or self.order
        self.marked_order = None
        self._entered_format = self._format

    # Gives the keys to the next text box, after the last one to the first.
    def move_on(self) -> None:
        place = -1 if self.focused is None else TEXT_BOXES.index(self.focused)
        self.focused = TEXT_BOXES[(place + 1) % len(TEXT_BOXES)]

    # Marks the whole text of the text box with the keys.
    def mark_all(self) -> None:
        self._is_all_marked = True

    # Types the text into the date format when it has the keys: in the place of a marked text, else behind it.
    def type_text(self, text: str) -> None:
        if self.focused == FORMAT_LABEL:
            self._format = text if self._is_all_marked else self._format + text
            self._is_all_marked = False

    # The place of the dropdown on a page that has the dates at the place.
    def dropdown_area(self, left: float, top: float) -> Rectangle:
        return Rectangle(left, top, WIDTH, HEIGHT)

    # The dropdown and below it the text boxes, on a page that has the dates at the place, with the warning beside a
    # date format that is not good. Of the faults, one leaves the example of a date in the first order, one takes a bad
    # format for the name of a file, and one leaves out the warning.
    def controls(self, left: float, top: float) -> tuple[Control, ...]:
        order = FIRST_ORDER if Fault.DATE_EXAMPLE_IGNORES_THE_ORDER in self._faults else self.order
        is_bad = REFUSED in self._format
        name = self._format if is_bad and Fault.BAD_DATE_FORMAT_NAMES_THE_FILES in self._faults else FIRST_NAME
        dropdown = Control(Role.COMBO_BOX, ORDER_LABEL, self.dropdown_area(left, top), self.order,
            focused=self.marked_order is not None)
        boxes = tuple(Control(Role.TEXT_BOX, label, Rectangle(left, top + place * DISTANCE, WIDTH, HEIGHT), text,
            focused=label == self.focused)
            for place, (label, text) in enumerate(zip(TEXT_BOXES, (EXAMPLES[order], self._format, name)), 1))
        warning = Control(Role.BUTTON, WARNING, Rectangle(left + WIDTH, top + 2 * DISTANCE, WARNING_SIZE,
            WARNING_SIZE))
        has_warning = is_bad and Fault.BAD_DATE_FORMAT_HAS_NO_WARNING not in self._faults
        return (dropdown, *boxes, *((warning,) if has_warning else ()))
