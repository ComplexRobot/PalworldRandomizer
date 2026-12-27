from dataclasses import dataclass


# What the page of the app told of its state after a failure.
@dataclass(frozen=True)
class PageAccount:
    # The state in words, or why the page told none.
    text: str
    # Whether the page itself answered.
    answered: bool
