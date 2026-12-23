# The commit status in which a pull request shows its Mac tests.
from dataclasses import dataclass


# A commit status: GitHub's state, which is pending, success, failure or error, a text and an address, or none.
@dataclass(frozen=True)
class Status:
    state: str
    description: str
    url: str = ""
