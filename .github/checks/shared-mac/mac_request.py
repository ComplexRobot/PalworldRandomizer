# A run of the workflow Mac tests, which asks for one Mac on behalf of one pull request.
from dataclasses import dataclass

QUEUED = "queued"
COMPLETED = "completed"
SUCCESS = "success"
CANCELED = "cancelled"

# The conclusion that stands for GitHub's failure when GitHub had no Mac for the run.
WITHDRAWN = "withdrawn"


# The newest such run for a head: its ID, GitHub's status of the run, its conclusion, when it started, in seconds since
# 1970, and whether a person asked for it.
@dataclass(frozen=True)
class MacRequest:
    run: int
    status: str
    conclusion: str = ""
    started: float = 0
    is_by_hand: bool = False

    # Whether the run waits for a Mac.
    @property
    def is_waiting(self) -> bool:
        return self.status == QUEUED

    # Whether the run ended.
    @property
    def has_ended(self) -> bool:
        return self.status == COMPLETED

    # Whether the run got a Mac and ended with an error.
    @property
    def has_failed(self) -> bool:
        return self.has_ended and self.conclusion not in (SUCCESS, CANCELED, WITHDRAWN)