# The end of a test before its last step.
from mark import Mark


# Carries the mark of the result and its description.
class Stopped(Exception):
    # Keeps the mark and the description.
    def __init__(self, mark: Mark, description: str) -> None:
        super().__init__(description)
        self.mark = mark
        self.description = description