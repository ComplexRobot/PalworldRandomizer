from cases.language_cases import LANGUAGE

# The languages in the order of the list.
LANGUAGE_NAMES = ("English", LANGUAGE, "Italiano")


# The language list of the simulated app: the place of the chosen language, and that of the row with the keys while the
# list is open, None while it is closed.
class SimulatedLanguages:
    # Starts closed, with the first language chosen.
    def __init__(self) -> None:
        self.chosen = 0
        self.focused_row: int | None = None

    # Opens the list with the keys on the chosen language.
    def open(self) -> None:
        self.focused_row = self.chosen

    # Closes the list.
    def close(self) -> None:
        self.focused_row = None

    # Chooses the language at the place and closes the list.
    def choose(self, place: int) -> None:
        self.chosen = place
        self.close()

    # Moves the keys in the open list by the step, round its ends.
    def move(self, step: int) -> None:
        if self.focused_row is not None:
            self.focused_row = (self.focused_row + step) % len(LANGUAGE_NAMES)
