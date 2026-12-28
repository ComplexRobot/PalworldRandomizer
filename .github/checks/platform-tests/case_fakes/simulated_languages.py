from __future__ import annotations

from case_fakes.fault import Fault
from case_fakes.marked_place import marked_place
from cases.language_cases import FIRST_LANGUAGE, LANGUAGE

# The languages in the order of the list.
LANGUAGE_NAMES = (FIRST_LANGUAGE, LANGUAGE, "Italiano")


# The languages of the simulated app: the place of the one that the language list marks as chosen, that of its row with
# the keys while it is open, that of the language that the dropdown of the Settings page shows, and that of the choice
# with the mark while this one is open. The place of the row with the keys is None while the list is closed, and that of
# the choice with the mark while the dropdown is.
class SimulatedLanguages:
    # Starts closed, with the first language chosen. The faults change what the list and the dropdown do.
    def __init__(self, faults: frozenset[Fault]) -> None:
        self._faults = faults
        self.chosen = 0
        self.focused_row: int | None = None
        self.in_dropdown = 0
        self.marked_choice: int | None = None

    # The languages after the app started again. They keep the chosen one, unless the matching fault forgets it.
    def restarted(self) -> SimulatedLanguages:
        languages = SimulatedLanguages(self._faults)

        if Fault.RELOAD_FORGETS_THE_LANGUAGE not in self._faults:
            languages._choose(self.chosen)

        return languages

    # Opens the list with the keys on the chosen language.
    def open(self) -> None:
        self.focused_row = self.chosen

    # Closes the list.
    def close(self) -> None:
        self.focused_row = None

    # Moves the keys in the open list by the step, round its ends.
    def move(self, step: int) -> None:
        if self.focused_row is not None:
            self.focused_row = (self.focused_row + step) % len(LANGUAGE_NAMES)

    # Chooses the language at the place in the list, which one fault leaves out of the dropdown.
    def choose_in_list(self, place: int) -> None:
        before = self.in_dropdown
        self._choose(place)

        if Fault.DROPDOWN_IGNORES_THE_LANGUAGE_LIST in self._faults:
            self.in_dropdown = before

    # Opens the dropdown with the mark on its language. Of the faults, one leaves it shut, and one makes it take the
    # last language at once.
    def open_dropdown(self) -> None:
        if Fault.DROPDOWN_STAYS_SHUT in self._faults:
            return

        self.marked_choice = self.in_dropdown

        if Fault.DROPDOWN_CHANGES_AT_THE_CLICK in self._faults:
            self.in_dropdown = -1

    # Marks the first choice of the open dropdown whose name starts with the letter.
    def mark(self, letter: str) -> None:
        if self.marked_choice is not None:
            self.marked_choice = marked_place(letter, LANGUAGE_NAMES, self.marked_choice)

    # Takes the Enter key, which chooses the marked language of the open dropdown and closes it. Of the faults, one
    # leaves it open, one chooses nothing, and one leaves the language list as it was.
    def press_enter(self) -> None:
        before, marked = self.chosen, self.marked_choice

        if Fault.DROPDOWN_STAYS_OPEN not in self._faults:
            self.marked_choice = None

        if marked is None or Fault.DROPDOWN_CHOOSES_NOTHING in self._faults:
            return

        self._choose(marked)

        if Fault.LANGUAGE_LIST_IGNORES_THE_DROPDOWN in self._faults:
            self.chosen = before

    # Chooses the language at the place for the list and the dropdown and closes the list.
    def _choose(self, place: int) -> None:
        self.chosen = place
        self.in_dropdown = place
        self.close()
