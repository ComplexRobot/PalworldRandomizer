# What GitHub said at one moment about the pull requests and their Mac tests, and what follows from it.
from collections.abc import Mapping
from dataclasses import dataclass

from entry import Entry
from kind import Kind
from pull_request import PullRequest
from tests_state import TestsState

RESULTS = {Kind.PASSED, Kind.FAILED, Kind.INCOMPLETE}

# The shortest pause before a Mac is asked for again after two tries without a result.
PAUSE_SECONDS = 1800


# The open pull requests, the log of each head, the pull requests whose heads lie below each head, the jobs with a Mac
# that have not ended, and the runs that wait for a Mac.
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

    # The last entry of the head's log when it is a result, and None otherwise.
    def result(self, head: str) -> Entry | None:
        log = self.log(head)
        return log[-1] if log and log[-1].kind in RESULTS else None

    # Whether a job that has not ended tests the head.
    def is_in_test(self, head: str) -> bool:
        log = self.log(head)
        return bool(log) and log[-1].kind is Kind.TAKEN and log[-1].job in self.live_jobs

    # The number of times in a row that a Mac had the head and gave no result, up to the end of its log.
    def lost_tries(self, head: str) -> int:
        count = 0

        for entry in reversed(self.log(head)):
            if entry.kind in RESULTS or entry.kind is Kind.FREED:
                break

            count += entry.kind is Kind.TAKEN

        return count - self.is_in_test(head)

    # The number of the first failed pull request that the head contains, or None.
    def failed_below(self, head: str) -> int | None:
        return next((lower.number for lower in self.below.get(head, ())
            if (result := self.result(lower.head)) is not None and result.kind is Kind.FAILED), None)

    # Whether the head still needs a Mac: it has no result, no other test of it is red and it contains no failed head.
    def needs_mac(self, pull_request: PullRequest) -> bool:
        head = pull_request.head
        return (pull_request.is_eligible and pull_request.tests is not TestsState.RED and self.result(head) is None
            and self.failed_below(head) is None)

    # Whether the pull request waits for a test on a Mac. That does not depend on its own request, so that a Mac that is
    # there also tests a head for which GitHub had none.
    def is_waiting(self, pull_request: PullRequest) -> bool:
        return pull_request.is_ready and self.needs_mac(pull_request) and not self.is_in_test(pull_request.head)

    # When a Mac may be asked for again for the pull request, in seconds since 1970: at once after the first try without
    # a result, and after a pause that grows with each further one. A request that failed before it had the head pauses
    # as well. A Mac that is there takes the head without a pause.
    def next_request(self, pull_request: PullRequest) -> float:
        request = pull_request.request
        log = self.log(pull_request.head)
        tries = self.lost_tries(pull_request.head)

        if tries == 0 and (request is None or not request.has_failed):
            return 0

        last = max(request.started if request is not None else 0, log[-1].written if log else 0)
        return last + PAUSE_SECONDS * (tries - 1) ** 2

    # The pull requests below the head that wait for a Mac or are in test.
    def untested_below(self, head: str) -> list[PullRequest]:
        return [lower for lower in self.below.get(head, ()) if self.is_waiting(lower) or self.is_in_test(lower.head)]

    # The pull requests that wait for a Mac, in the order in which the job tests them: first those whose other tests are
    # all green. Among these and among the rest first those with the fewest tries without a result, then those above no
    # untested one, then the one that the most others contain. A head that this job failed to test is left to another.
    def waiting(self, job: tuple[int, int]) -> list[PullRequest]:
        above = [lower.head for lowers in self.below.values() for lower in lowers]
        candidates = (found for found in self.pull_requests if self.is_waiting(found)
            and not any(entry.kind is Kind.FAULT and entry.job == job for entry in self.log(found.head)[-1:]))
        return sorted(candidates, key=lambda found: (found.tests is not TestsState.GREEN, self.lost_tries(found.head),
            bool(self.untested_below(found.head)), -above.count(found.head), found.number))

    # Why the test of the head must stop before its end, or None: the head is no longer that of an open pull request
    # that the Macs test, another test of it failed, or a head below it did.
    def reason_to_stop(self, head: str) -> str | None:
        found = next((found for found in self.pull_requests if found.head == head and found.is_eligible), None)

        if found is None:
            return "The pull request has another head, is closed or is a draft."

        if found.tests is TestsState.RED:
            return "Another test of the pull request failed."

        failed = self.failed_below(head)
        return None if failed is None else f"The head contains that of #{failed}, which failed."