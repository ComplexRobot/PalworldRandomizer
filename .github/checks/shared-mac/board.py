# The open pull requests at one moment, and what follows from them for the Macs.
import re
from collections.abc import Mapping, Set
from dataclasses import dataclass, replace

from mark import Mark
from pull_request import PullRequest
from status import ERROR, PENDING, SUCCESS, Status
from tests_state import TestsState

RESULTS = (Mark.PASSED, Mark.FAILED, Mark.INCOMPLETE)

# The text of a head that needs no Mac. Such a head has the mark of a passed one, because a Mac can still run programs
# of an earlier commit, which fail on a mark that they do not know.
NOT_NEEDED = "Not needed: the pull request changes no file that the tests on macOS use"

# The texts of a head that no Mac had yet, by the state of its other tests.
WAITING_TEXTS = {
    TestsState.GREEN: "Waits for a Mac",
    TestsState.RUNNING: "Waits for a Mac, while the other tests run",
    TestsState.MISSING: "Waits until the other tests start",
    TestsState.CANCELED: "Waits until the canceled tests run again",
}

# The end of a text that counts the Macs in a row that ended during the test of the head.
ENDED_MACS = re.compile(r"Macs that ended during its test: (\d+)$")


# The number of Macs that the text of the status counts.
def ended_macs(status: Status) -> int:
    counted = ENDED_MACS.search(status.description)
    return int(counted[1]) if counted else 0


# The text with the number of Macs that ended during the test, if any, so that the next status can count on.
def with_ended(text: str, count: int) -> str:
    return f"{text}. Macs that ended during its test: {count}" if count else text


# The pull requests by their heads, and for each head those of the others that it contains.
@dataclass(frozen=True)
class Board:
    pull_requests: Mapping[str, PullRequest]
    below: Mapping[str, Set[str]]

    # The same board with another status of the head.
    def with_status(self, head: str, status: Status) -> "Board":
        changed = replace(self.pull_requests[head], status=status)
        return replace(self, pull_requests={**self.pull_requests, head: changed})

    # The pull requests whose heads the pull request contains.
    def lower(self, upper: PullRequest) -> list[PullRequest]:
        return [lower for head, lower in self.pull_requests.items() if head in self.below[upper.head]]

    # The first pull request that failed on a Mac and whose head the pull request contains, or None.
    def failed_below(self, upper: PullRequest) -> PullRequest | None:
        return next((lower for lower in self.lower(upper) if lower.status.mark is Mark.FAILED), None)

    # Whether one of the heads shows that a Mac tests it.
    def has_test(self) -> bool:
        return any(each.status.mark is Mark.TESTING for each in self.pull_requests.values())

    # Whether the head still needs the result of a Mac, also while one tests it. A Mac goes on when another test of the
    # head fails, because its result still counts after that test ran again.
    def needs_mac(self, pull_request: PullRequest) -> bool:
        mark = pull_request.status.mark
        return ((pull_request.tests is not TestsState.RED or mark is Mark.TESTING) and mark not in RESULTS
            and self.failed_below(pull_request) is None)

    # The pull requests that the Mac of the run may test, in their order: first those whose other tests are all green,
    # and among these and the rest first those that no Mac gave back, then the one that the most others contain.
    def waiting(self, run: int = 0) -> list[PullRequest]:
        containing = [head for heads in self.below.values() for head in heads]
        return sorted((each for each in self.pull_requests.values() if each.is_open_to(run) and self.needs_mac(each)),
            key=lambda each: (each.tests is not TestsState.GREEN, each.status.mark is Mark.LOST,
            -containing.count(each.head), each.number))

    # The status that the head must show. It is green only when the head passed and no head that it contains failed or
    # still needs a Mac, or when the head itself needs none.
    def shown(self, pull_request: PullRequest, run_url: str) -> Status:
        own = pull_request.status
        failed = self.failed_below(pull_request)

        if own.mark in (Mark.TESTING, Mark.FAILED, Mark.INCOMPLETE) or own.description == NOT_NEEDED:
            return own

        if failed is not None:
            text = f"Contains the head of #{failed.number}, which failed on macOS"
            return Status(ERROR, text, own.address, own.mark) if own.mark is Mark.PASSED else Status(ERROR, text)

        if own.mark is Mark.PASSED:
            untested = next((lower.number for lower in self.lower(pull_request) if self.needs_mac(lower)), None)
            return Status(SUCCESS, "Passed", own.address, own.mark) if untested is None else Status(PENDING,
                f"Passed. Waits for #{untested}, whose head it contains", own.address, own.mark)

        if pull_request.tests is TestsState.RED:
            return Status(ERROR, "Not tested: another test failed", f"{run_url}/{pull_request.tests_run}")

        if own.mark is Mark.LOST:
            text = with_ended("Waits for a Mac. The last one gave no result", ended_macs(own))
            return Status(PENDING, text, own.address, own.mark)

        return Status(PENDING, with_ended(WAITING_TEXTS[pull_request.tests], ended_macs(own)))