# A run of mac-tests.yml, which asks for one Mac on behalf of one head.
from dataclasses import dataclass

IN_PROGRESS = "in_progress"
COMPLETED = "completed"


# The ID of the run, the head for which it asks, GitHub's status of it, when it started, in seconds since 1970, and
# whether something else than the start of a Tests run started it.
@dataclass(frozen=True)
class MacRun:
    id: int
    head: str
    status: str
    started: float
    is_asked_for: bool = False

    # Whether GitHub calls the run one in progress. It has a Mac then, unless somebody canceled it before it got one.
    @property
    def is_in_progress(self) -> bool:
        return self.status == IN_PROGRESS

    # Whether the run ended.
    @property
    def has_ended(self) -> bool:
        return self.status == COMPLETED