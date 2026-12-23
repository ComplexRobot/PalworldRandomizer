# Brings the logs, the statuses and the requests for a Mac of all pull requests in line with what is known.
import time

from display import status_of
from entry import Entry
from kind import Kind
from pull_request import PullRequest
from snapshot import Snapshot
from tests_state import TestsState

# The most passes of settle. Each ends with a new look at GitHub, so that a status that another job wrote from an older
# look is written anew.
MOST_PASSES = 5


# Frees each head that needs a new test and writes each status that differs from what its head must show, until neither
# changes anything. Then cancels each run that waits for a Mac that no head needs, and returns the last snapshot. The
# entries name the job, a run and its attempt.
def settle(hub, job: tuple[int, int]) -> Snapshot:
    snapshot = hub.snapshot()

    for _ in range(MOST_PASSES):
        if not any([free_heads(hub, snapshot, job), show(hub, snapshot)]):
            break

        snapshot = hub.snapshot()

    needed = {found.request.run for found in snapshot.pull_requests
        if found.request is not None and snapshot.needs_mac(found)}

    for run in sorted(snapshot.waiting_runs - needed):
        hub.cancel(run)

    return snapshot


# Asks again for a Mac for each head whose request ended without a result for it. A head without a request that GitHub
# still lists waits for the Mac of another one.
def ask_again(hub, snapshot: Snapshot) -> None:
    for found in snapshot.pull_requests:
        if snapshot.is_waiting(found) and found.request is not None and found.request.has_ended \
            and time.time() >= snapshot.next_request(found):
            hub.ask(found.head, found.request)


# Frees each head whose result a newer request or run replaces, and returns whether it freed any.
def free_heads(hub, snapshot: Snapshot, job: tuple[int, int]) -> bool:
    outdated = [found.head for found in snapshot.pull_requests if is_outdated(snapshot, found)]
    return any([hub.append(head, len(snapshot.log(head)) + 1, Entry(Kind.FREED, *job, time.time()))
        for head in outdated])


# Whether the head has a result, and a person asked for a Mac since, or the head lacked something and its Tests run
# ended green since.
def is_outdated(snapshot: Snapshot, pull_request: PullRequest) -> bool:
    result = snapshot.result(pull_request.head)
    request = pull_request.request

    if result is None or pull_request.is_fork:
        return False

    is_asked = request is not None and request.is_by_hand and result.written < request.started
    has_new_tests = pull_request.tests is TestsState.GREEN and result.written < pull_request.tests_changed
    return is_asked or result.kind is Kind.INCOMPLETE and has_new_tests


# Writes each status that differs from what its head must show, and returns whether it wrote any.
def show(hub, snapshot: Snapshot) -> bool:
    written = False

    for pull_request in snapshot.pull_requests:
        status = status_of(snapshot, pull_request, hub.run_url)

        if status != pull_request.shown:
            hub.show(pull_request.head, status)
            written = True

    return written