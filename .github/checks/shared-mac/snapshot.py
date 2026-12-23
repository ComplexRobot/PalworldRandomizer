# What GitHub said at one moment about the pull requests and their Mac tests, and what follows from it.
from collections.abc import Mapping
from dataclasses import dataclass

from entry import Entry
from kind import Kind
from mac_request import CANCELED, SUCCESS, WITHDRAWN
from pull_request import PullRequest
from tests_state import TestsState

RESULTS = {Kind.PASSED, Kind.FAILED, Kind.CONTAINS_FAILED}
FAILURES = {Kind.FAILED, Kind.CONTAINS_FAILED}

# The number of jobs in a row that may end during the test of a head before no other one takes it.
MOST_LOST_JOBS = 3


# The open pull requests, the log of each head, the pull requests whose heads lie below each head, the jobs that have
# not ended among those that took a head last, and the runs that wait for a Mac.
@dataclass(frozen=True)
class Snapshot:
    pull_requests: tuple[PullRequest, ...]
    logs: Mapping[str, tuple[Entry, ...]]
    below: Mapping[str, tuple[PullRequest, ...]]
    live_jobs: frozenset[tuple[int, int]]
    waiting_runs: frozenset[int]

    # The entries of the head's log.
    def log(self, head: str) -> tuple[Entry, ...]:
        return self.logs.get(head, ())

    # The last entry of the head's log, or None when the log is empty or the entry freed the head.
    def last(self, head: str) -> Entry | None:
        entry = self.log(head)[-1] if self.log(head) else None
        return None if entry is None or entry.kind is Kind.FREED else entry

    # The last entry of the head's log when it is a result, and None otherwise.
    def result(self, head: str) -> Entry | None:
        entry = self.last(head)
        return entry if entry is not None and entry.kind in RESULTS else None

    # Whether a job that has not ended tests the head.
    def is_in_test(self, head: str) -> bool:
        entry = self.last(head)
        return entry is not None and entry.kind is Kind.TAKEN and entry.job in self.live_jobs

    # The number of jobs in a row that ended during the test of the head, up to the end of its log.
    def lost_jobs(self, head: str) -> int:
        entries = self.log(head)
        others = [place for place, entry in enumerate(entries, 1) if entry.kind is not Kind.TAKEN]
        return len(entries) - max(others, default=0) - self.is_in_test(head)

    # Whether a job may take the head: it has no result, is not in test, contains no failed one and has not lost too
    # many jobs.
    def may_be_taken(self, head: str) -> bool:
        return (self.result(head) is None and not self.is_in_test(head) and self.failed_below(head) is None
            and self.lost_jobs(head) < MOST_LOST_JOBS)

    # The number of the failed pull request that the head contains, or None. A pull request below that contains a failed
    # one itself names that one.
    def failed_below(self, head: str) -> int | None:
        for lower in self.below.get(head, ()):
            result = self.result(lower.head)

            if result is not None and result.kind in FAILURES:
                return result.failed_below or lower.number

        return None

    # Whether the pull request waits for a test on a Mac. That does not depend on its own request, so that a Mac that is
    # there also tests a head for which GitHub had none.
    def is_waiting(self, pull_request: PullRequest) -> bool:
        return pull_request.is_ready and self.may_be_taken(pull_request.head) and not self.is_given_up(pull_request)

    # Whether the head has neither a result nor a chance of one, because no new request would help: too many jobs ended
    # during its test, or the job of its request failed before it took any head. A canceled request stands.
    def is_given_up(self, pull_request: PullRequest) -> bool:
        head = pull_request.head
        request = pull_request.request
        has_failed = (request is not None and request.has_ended
            and request.conclusion not in (SUCCESS, CANCELED, WITHDRAWN))
        has_worked = has_failed and any(entry.run == request.run for entries in self.logs.values() for entry in entries)
        return (self.result(head) is None and not self.is_in_test(head)
            and (self.lost_jobs(head) >= MOST_LOST_JOBS or has_failed and not has_worked))

    # The pull requests below the head that wait for a Mac or are in test.
    def untested_below(self, head: str) -> list[PullRequest]:
        return [lower for lower in self.below.get(head, ()) if self.is_waiting(lower) or self.is_in_test(lower.head)]

    # The pull requests that wait for a Mac, in the order of their tests: first those whose other tests are all green.
    # Among these and among the rest first those above no untested one, then the one that contains the fewest others,
    # then the one that the most others contain.
    def waiting(self) -> list[PullRequest]:
        above = [lower.head for lowers in self.below.values() for lower in lowers]
        return sorted((candidate for candidate in self.pull_requests if self.is_waiting(candidate)),
            key=lambda candidate: (candidate.tests is not TestsState.GREEN, bool(self.untested_below(candidate.head)),
                len(self.below.get(candidate.head, ())), -above.count(candidate.head), candidate.number))

    # Why the test of the head must stop before its end, or None: the head is no longer that of an open pull request
    # that the Macs test, another test of it failed, or a head below it did.
    def reason_to_stop(self, head: str) -> str | None:
        found = next((found for found in self.pull_requests if found.head == head and found.is_eligible), None)

        if found is None:
            return "The pull request has another head or is closed."

        if found.tests is TestsState.RED:
            return "Another test of the pull request failed."

        failed = self.failed_below(head)
        return None if failed is None else f"The head contains that of #{failed}, which failed."
