from cases.language_cases import FIRST_LANGUAGE, LANGUAGE

# The languages in the order of the list.
LANGUAGE_NAMES = (FIRST_LANGUAGE, LANGUAGE, "Italiano")


# The languages of the simulated app: the place of the one that the language list marks as chosen, that of its row with
# the keys while it is open, that of the language that the dropdown of the Settings page shows, and that of the choice
# with the mark while this one is open. The place of the row with the keys is None while the list is closed, and that of
# the choice with the mark while the dropdown is.
class SimulatedLanguages:
    # Starts closed, with the first language chosen.
    def __init__(self) -> None:
        self.chosen = 0
        self.focused_row: int | None = None
        self.in_dropdown = 0
        self.marked_choice: int | None = None

    # Opens the list with the keys on the chosen language.
    def open(self) -> None:
        self.focused_row = self.chosen

    # Closes the list.
    def close(self) -> None:
        self.focused_row = None

    # Chooses the language at the place for the list and the dropdown and closes the list.
    def choose(self, place: int) -> None:
        self.chosen = place
        self.in_dropdown = place
        self.close()

    # Opens the dropdown with the mark on its language.
    def open_dropdown(self) -> None:
        self.marked_choice = self.in_dropdown

    # Marks the first choice of the open dropdown whose name starts with the letter.
    def mark(self, letter: str) -> None:
        self.marked_choice = next((place for place, name in enumerate(LANGUAGE_NAMES)
            if name.lower().startswith(letter)), self.marked_choice)

    # Moves the keys in the open list by the step, round its ends.
    def move(self, step: int) -> None:
        if self.focused_row is not None:
            self.focused_row = (self.focused_row + step) % len(LANGUAGE_NAMES)
