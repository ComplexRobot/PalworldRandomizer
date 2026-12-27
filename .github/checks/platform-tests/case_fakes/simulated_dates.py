from __future__ import annotations

from case_fakes.fault import Fault
from cases.date_cases import (CHOSEN_CLOCK, CHOSEN_ORDER, CHOSEN_SEPARATOR, CLOCK_LABEL, EXAMPLE_LABEL, EXAMPLES,
    FIRST_CLOCK, FIRST_FORMAT, FIRST_NAME, FIRST_ORDER, FIRST_SEPARATOR, FORMAT_LABEL, NAME_LABEL, ORDER_LABEL,
    SEPARATOR_LABEL, WARNING)
from cases.geometry import right
from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role

# The choices of each dropdown as it lists them, the first one chosen at a first start.
CHOICES = {ORDER_LABEL: (FIRST_ORDER, CHOSEN_ORDER), SEPARATOR_LABEL: (FIRST_SEPARATOR, CHOSEN_SEPARATOR),
    CLOCK_LABEL: (FIRST_CLOCK, CHOSEN_CLOCK)}

# The faults that leave the first choice of each dropdown in the example, and those that forget the chosen one at a
# reload.
IGNORED_CHOICES = {ORDER_LABEL: Fault.DATE_EXAMPLE_IGNORES_THE_ORDER,
    SEPARATOR_LABEL: Fault.DATE_EXAMPLE_IGNORES_THE_SEPARATOR, CLOCK_LABEL: Fault.DATE_EXAMPLE_IGNORES_THE_CLOCK}
FORGOTTEN_CHOICES = {ORDER_LABEL: Fault.RELOAD_FORGETS_THE_DATE_ORDER,
    SEPARATOR_LABEL: Fault.RELOAD_FORGETS_THE_DATE_SEPARATOR, CLOCK_LABEL: Fault.RELOAD_FORGETS_THE_CLOCK}

# What each separator puts between the parts of a date, and the time of the example on each clock.
SEPARATORS = {FIRST_SEPARATOR: "/", CHOSEN_SEPARATOR: "-"}
TIMES = {FIRST_CLOCK: "5:08 PM", CHOSEN_CLOCK: "17:08"}

# The text boxes in the order in which the Tab key goes through them.
TEXT_BOXES = (EXAMPLE_LABEL, FORMAT_LABEL, NAME_LABEL)

# The character that the simulated app refuses in a date format.
REFUSED = ":"

# The size of each control, with the width of the narrow dropdowns, how far the top of one row lies below that of the
# row before, and the size of the warning.
WIDTH = 200
NARROW_WIDTH = 140
HEIGHT = 30
DISTANCE = 40
WARNING_SIZE = 24

# The place of each dropdown in the row that the three share.
DROPDOWNS = {ORDER_LABEL: Rectangle(0, 0, WIDTH, HEIGHT),
    SEPARATOR_LABEL: Rectangle(WIDTH, 0, NARROW_WIDTH, HEIGHT),
    CLOCK_LABEL: Rectangle(WIDTH + NARROW_WIDTH, 0, NARROW_WIDTH, HEIGHT)}


# The dates on the Settings page of the simulated app: the choice of each dropdown, the label of the open dropdown with
# the choice that it marks, or None while all are closed, the text of the date format, the one at the last press of
# Enter, and the label of the text box with the keys, or None. The app shows the name of a file only in the first
# format.
class SimulatedDates:
    # Starts with the first choices and the first format, without the keys. The faults change what the dates do.
    def __init__(self, faults: frozenset[Fault]) -> None:
        self._faults = faults
        self._format = FIRST_FORMAT
        self._entered_format = FIRST_FORMAT
        self._is_all_marked = False
        self._chosen = {label: choices[0] for label, choices in CHOICES.items()}
        self.marked: tuple[str, str] | None = None
        self.focused: str | None = None

    # The dates after the app started again. They keep the choices alone, but a fault for each forgets it, and one
    # keeps a date format that is not good once the user pressed Enter.
    def restarted(self) -> SimulatedDates:
        dates = SimulatedDates(self._faults)
        dates._chosen.update((label, choice) for label, choice in self._chosen.items()
            if FORGOTTEN_CHOICES[label] not in self._faults)

        if Fault.RELOAD_KEEPS_A_BAD_DATE_FORMAT in self._faults:
            dates._format = self._entered_format

        return dates

    # Opens the dropdown that is as far from the left end of their row, with the mark on its chosen choice.
    def open_dropdown(self, distance: float) -> None:
        label = next(label for label, place in DROPDOWNS.items() if distance < right(place))
        self.focused = None
        self.marked = label, self._chosen[label]

    # Marks the first choice of the open dropdown whose name starts with the letter.
    def mark(self, letter: str) -> None:
        if self.marked is not None:
            label, marked = self.marked
            self.marked = label, next((choice for choice in CHOICES[label] if choice.lower().startswith(letter)),
                marked)

    # Takes the Enter key: chooses the marked choice of the open dropdown and closes it, and takes the date format.
    def press_enter(self) -> None:
        if self.marked is not None:
            label, choice = self.marked
            self._chosen[label] = choice
            self.marked = None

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

    # The place of the row of dropdowns on a page that has the dates at the place.
    def dropdown_area(self, left: float, top: float) -> Rectangle:
        return Rectangle(left, top, right(DROPDOWNS[CLOCK_LABEL]), HEIGHT)

    # The example of a date in the form that the user chose. A fault for each dropdown takes its first choice instead.
    def _example(self) -> str:
        order, separator, clock = (choices[0] if IGNORED_CHOICES[label] in self._faults else self._chosen[label]
            for label, choices in CHOICES.items())
        date, _, _ = EXAMPLES[order].partition(" ")
        return f"{date.replace(SEPARATORS[FIRST_SEPARATOR], SEPARATORS[separator])} {TIMES[clock]}"

    # The dropdowns and below them the text boxes, on a page that has the dates at the place, with the warning beside a
    # date format that is not good. Of the faults, one takes a bad format for the name of a file, and one leaves out the
    # warning.
    def controls(self, left: float, top: float) -> tuple[Control, ...]:
        is_bad = REFUSED in self._format
        name = self._format if is_bad and Fault.BAD_DATE_FORMAT_NAMES_THE_FILES in self._faults else FIRST_NAME
        open_label = None if self.marked is None else self.marked[0]
        dropdowns = tuple(Control(Role.COMBO_BOX, label, Rectangle(left + place.left, top, place.width, place.height),
            self._chosen[label], focused=label == open_label, expanded=label == open_label)
            for label, place in DROPDOWNS.items())
        boxes = tuple(Control(Role.TEXT_BOX, label, Rectangle(left, top + place * DISTANCE, WIDTH, HEIGHT), text,
            focused=label == self.focused)
            for place, (label, text) in enumerate(zip(TEXT_BOXES, (self._example(), self._format, name)), 1))
        warning = Control(Role.BUTTON, WARNING, Rectangle(left + WIDTH, top + 2 * DISTANCE, WARNING_SIZE,
            WARNING_SIZE))
        has_warning = is_bad and Fault.BAD_DATE_FORMAT_HAS_NO_WARNING not in self._faults
        return (*dropdowns, *boxes, *((warning,) if has_warning else ()))
