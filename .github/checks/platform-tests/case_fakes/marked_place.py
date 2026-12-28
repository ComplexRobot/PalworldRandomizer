from collections.abc import Sequence


# The place of the choice that a typed letter marks in an open dropdown of the simulated app: the first one whose name
# starts with the letter, or the marked place when no name does.
def marked_place(letter: str, choices: Sequence[str], marked: int) -> int:
    return next((place for place, choice in enumerate(choices) if choice.lower().startswith(letter)), marked)
