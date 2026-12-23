# An open pull request.
from dataclasses import dataclass

from mac_request import MacRequest
from status import Status
from tests_state import TestsState


# One pull request with its head commit, the ID and the state of the newest Tests run of the head, the head's request
# for a Mac and the status that the head shows.
@dataclass(frozen=True)
class PullRequest:
    number: int
    head: str
    is_draft: bool = False
    is_fork: bool = False
    tests_run: int = 0
    tests: TestsState = TestsState.GREEN
    request: MacRequest | None = None
    shown: Status | None = None

    # Whether the Macs test the pull request at all.
    @property
    def is_eligible(self) -> bool:
        return not self.is_draft and not self.is_fork

    # Whether a Mac may test the head now: no other test of it is red or canceled.
    @property
    def is_ready(self) -> bool:
        return self.is_eligible and self.tests in (TestsState.GREEN, TestsState.RUNNING)
