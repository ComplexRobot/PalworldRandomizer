# Brings the logs, the statuses and the requests for a Mac of all pull requests in line with what is known.
import time

from display import status_of
from entry import Entry
from kind import Kind
from pull_request import PullRequest
from snapshot import FAILURES, Snapshot
from tests_state import TestsState

# The most passes of settle. Each ends with a new look at GitHub, so that a status that another job wrote from an older
# look is written anew.
MOST_PASSES = 5


# Writes the entries that follow from what is known and each status that differs from what its head must show, until
# neither changes anything. Then cancels each run that waits for a Mac that no head needs, and returns the last
# snapshot. The job is the run and the attempt that write.
def settle(hub, job: tuple[int, int]) -> Snapshot:
    snapshot = hub.snapshot()

    for _ in range(MOST_PASSES):
        if not any([write_entries(hub, snapshot, job), show(hub, snapshot)]):
            break

        snapshot = hub.snapshot()

    for run in sorted(snapshot.waiting_runs - needed_runs(snapshot)):
        hub.cancel(run)

    return snapshot


# Asks for a Mac for each head whose request ended without a result for it.
def ask_again(hub, snapshot: Snapshot) -> None:
    for pull_request in snapshot.pull_requests:
        head = pull_request.head
        has_ended = pull_request.request is None or pull_request.request.has_ended

        if pull_request.is_ready and has_ended and snapshot.may_be_taken(head) \
            and not snapshot.is_given_up(pull_request):
            hub.ask(head, pull_request.request)


# The newest request of each head that may still need a Mac: it has no result, and no other test of it is red.
def needed_runs(snapshot: Snapshot) -> set[int]:
    return {found.request.run for found in snapshot.pull_requests if found.request is not None and found.is_eligible
        and found.tests is not TestsState.RED and snapshot.result(found.head) is None}


# Writes the entry that each head's log lacks, and returns whether it wrote any.
def write_entries(hub, snapshot: Snapshot, job: tuple[int, int]) -> bool:
    written = False

    for pull_request in snapshot.pull_requests:
        entry = missing_entry(snapshot, pull_request, job)

        if entry is not None:
            place = len(snapshot.log(pull_request.head)) + 1
            written = hub.append(pull_request.head, place, entry) or written

    return written


# The entry that the log of the pull request's head lacks, or None. A head that contains a failed one gets that as its
# result, also when it passed before. A request that a person made after the last entry frees the head. A head in test
# is left to its job.
def missing_entry(snapshot: Snapshot, pull_request: PullRequest, job: tuple[int, int]) -> Entry | None:
    head = pull_request.head

    if pull_request.is_fork or snapshot.is_in_test(head):
        return None

    last = snapshot.last(head)
    failed = snapshot.failed_below(head)

    if failed is not None:
        return None if last is not None and last.kind in FAILURES else contains_failed(failed, job, last)

    request = pull_request.request
    is_asked = request is not None and request.is_by_hand and last is not None and last.written < request.started
    return Entry(Kind.FREED, *job, time.time()) if is_asked else None


# The result of a head that contains the failed head of the pull request with the number. Keeps the address of the log
# that the entry before it names, if any.
def contains_failed(number: int, job: tuple[int, int], before: Entry | None) -> Entry:
    return Entry(Kind.CONTAINS_FAILED, *job, time.time(), f"Contains the head of #{number}, which failed on macOS",
        before.url if before is not None else "", number)


# Writes each status that differs from what its head must show, and returns whether it wrote any.
def show(hub, snapshot: Snapshot) -> bool:
    written = False

    for pull_request in snapshot.pull_requests:
        status = status_of(snapshot, pull_request, hub.run_url)

        if status != pull_request.shown:
            hub.show(pull_request.head, status)
            written = True

    return written
