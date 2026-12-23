# An open pull request.
from dataclasses import dataclass

from mac_request import MacRequest
from status import Status
from tests_state import TestsState


# One pull request with its head commit and its base branch, the ID, the state and the last change, in seconds since
# 1970, of the newest Tests run of the head, the head's request for a Mac and the status that the head shows.
@dataclass(frozen=True)
class PullRequest:
    number: int
    head: str
    base: str = ""
    is_draft: bool = False
    is_fork: bool = False
    tests_run: int = 0
    tests: TestsState = TestsState.GREEN
    tests_changed: float = 0
    request: MacRequest | None = None
    shown: Status | None = None

    # Whether the Macs test the pull request at all.
    @property
    def is_eligible(self) -> bool:
        return not self.is_draft and not self.is_fork

    # Whether a Mac may test the head now: its other tests are green or run.
    @property
    def is_ready(self) -> bool:
        return self.is_eligible and self.tests in (TestsState.GREEN, TestsState.RUNNING)