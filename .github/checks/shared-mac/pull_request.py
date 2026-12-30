# An open pull request whose branch is in this repo.
from dataclasses import dataclass

from mark import Mark
from status import Status
from tests_state import TestsState


# One pull request with its head commit and its base branch, the ID, the state and the last change, in seconds since
# 1970, of the newest Tests run of the head, and the status Checks on macOS of the head.
@dataclass(frozen=True)
class PullRequest:
    number: int
    head: str
    base: str
    tests_run: int
    tests: TestsState
    tests_changed: float
    status: Status

    # Whether the Mac of the run tests the head.
    def is_tested_by(self, run: int) -> bool:
        return self.status.mark is Mark.TESTING and self.status.run == run

    # Whether the other tests of the head are green or run, without which no Mac gets it.
    @property
    def is_testable(self) -> bool:
        return self.tests in (TestsState.GREEN, TestsState.RUNNING)

    # Whether the Mac of the run may test the head next: its other tests are green or run, it has no result and no Mac,
    # and this one did not try it last.
    def is_open_to(self, run: int) -> bool:
        mark = self.status.mark
        return self.is_testable and (mark is Mark.WAITING or mark is Mark.LOST and self.status.run != run)

    # A name that no other test has, of this or another head, while a Mac tests the head.
    @property
    def test_name(self) -> str:
        return f"{self.number}-{self.head[:8]}-{self.status.written:.0f}"