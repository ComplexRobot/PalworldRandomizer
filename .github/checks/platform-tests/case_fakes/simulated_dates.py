from __future__ import annotations

from collections.abc import Mapping

from case_fakes.fault import Fault
from case_fakes.marked_place import marked_place
from cases.date_cases import (CHOSEN_CLOCK, CHOSEN_ORDER, CHOSEN_SEPARATOR, CHOSEN_TIME, CLOCK_LABEL, EXAMPLE_LABEL,
    EXAMPLES, FIRST_FORMAT, FIRST_NAME, FIRST_SEPARATOR, FIRST_TIME, FORMAT_LABEL, NAME_LABEL, ORDER_LABEL,
    SAME_AS_LANGUAGE, SEPARATOR_LABEL)

# The choices of each dropdown as it lists them, the first one chosen at a first start.
CHOICES = {ORDER_LABEL: (SAME_AS_LANGUAGE, CHOSEN_ORDER), SEPARATOR_LABEL: (FIRST_SEPARATOR, CHOSEN_SEPARATOR),
    CLOCK_LABEL: (SAME_AS_LANGUAGE, CHOSEN_CLOCK)}

# The faults that leave the first choice of each dropdown in the example, and those that forget the chosen one at a
# reload.
IGNORED_CHOICES = {ORDER_LABEL: Fault.DATE_EXAMPLE_IGNORES_THE_ORDER,
    SEPARATOR_LABEL: Fault.DATE_EXAMPLE_IGNORES_THE_SEPARATOR, CLOCK_LABEL: Fault.DATE_EXAMPLE_IGNORES_THE_CLOCK}
FORGOTTEN_CHOICES = {ORDER_LABEL: Fault.RELOAD_FORGETS_THE_DATE_ORDER,
    SEPARATOR_LABEL: Fault.RELOAD_FORGETS_THE_DATE_SEPARATOR, CLOCK_LABEL: Fault.RELOAD_FORGETS_THE_CLOCK}

# What each separator puts between the parts of a date, and the time of the example on each clock.
SEPARATORS = {FIRST_SEPARATOR: "/", CHOSEN_SEPARATOR: "-"}
TIMES = {SAME_AS_LANGUAGE: FIRST_TIME, CHOSEN_CLOCK: CHOSEN_TIME}

# The text boxes in the order in which the Tab key goes through them.
TEXT_BOXES = (EXAMPLE_LABEL, FORMAT_LABEL, NAME_LABEL)

# The character that the simulated app refuses in a date format.
REFUSED = ":"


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

    # The chosen choice of the dropdown with the label.
    def chosen(self, label: str) -> str:
        return self._chosen[label]

    # Opens the dropdown with the label, with the mark on its chosen choice.
    def open_dropdown(self, label: str) -> None:
        self.focused = None
        self.marked = label, self._chosen[label]

    # Marks the first choice of the open dropdown whose name starts with the letter.
    def mark(self, letter: str) -> None:
        if self.marked is not None:
            label, marked = self.marked
            choices = CHOICES[label]
            self.marked = label, choices[marked_place(letter, choices, choices.index(marked))]

    # Takes the Enter key: chooses the marked choice of the open dropdown and closes it, and takes the date format.
    # The matching fault closes the dropdown without the choice when this would follow the language again.
    def press_enter(self) -> None:
        if self.marked is not None:
            label, choice = self.marked
            self.marked = None

            if choice != SAME_AS_LANGUAGE or Fault.RETURN_TO_THE_LANGUAGE_CHANGES_NOTHING not in self._faults:
                self._chosen[label] = choice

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

    # The text of each text box by its label, in the order of TEXT_BOXES. The matching fault takes a bad date format for
    # the name of a file.
    @property
    def texts(self) -> Mapping[str, str]:
        names_files = self._is_bad and Fault.BAD_DATE_FORMAT_NAMES_THE_FILES in self._faults
        return dict(zip(TEXT_BOXES, (self._example(), self._format, self._format if names_files else FIRST_NAME)))

    # Whether the date format has a warning, as one that is not good does unless the matching fault leaves it out.
    @property
    def has_warning(self) -> bool:
        return self._is_bad and Fault.BAD_DATE_FORMAT_HAS_NO_WARNING not in self._faults

    # Whether the date format is not good.
    @property
    def _is_bad(self) -> bool:
        return REFUSED in self._format

    # The example of a date in the form that the user chose. A fault for each dropdown takes its first choice instead.
    def _example(self) -> str:
        order, separator, clock = (choices[0] if IGNORED_CHOICES[label] in self._faults else self._chosen[label]
            for label, choices in CHOICES.items())
        date, _, _ = EXAMPLES[order].partition(" ")
        return f"{date.replace(SEPARATORS[FIRST_SEPARATOR], SEPARATORS[separator])} {TIMES[clock]}"
