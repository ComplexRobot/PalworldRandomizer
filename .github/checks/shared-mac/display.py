# What each pull request shows about its Mac tests.
from kind import Kind
from pull_request import PullRequest
from snapshot import Snapshot
from status import Status
from tests_state import TestsState

PENDING = "pending"
ERROR = "error"

# The texts of a head that no Mac tests yet, by the state of its other tests.
WAITING_TEXTS = {
    TestsState.GREEN: "Waits for a Mac",
    TestsState.RUNNING: "Waits for a Mac, while the other tests run",
    TestsState.MISSING: "Waits until the other tests start",
    TestsState.CANCELED: "Waits until the canceled tests run again",
}


# The status that the head of the pull request must show. It is never green before the head has passed, so that the pull
# request does not look finished. The run_url is the address of the repo's runs.
def status_of(snapshot: Snapshot, pull_request: PullRequest, run_url: str) -> Status:
    entry = snapshot.last(pull_request.head)

    if entry is None or entry.kind is Kind.TAKEN:
        return _status_without_result(snapshot, pull_request, run_url)

    if entry.kind is Kind.PASSED:
        lower = snapshot.untested_below(pull_request.head)
        return (Status(PENDING, f"Passed. Waits for #{lower[0].number}, whose head it contains", entry.url) if lower
            else Status("success", entry.description, entry.url))

    return Status("failure" if entry.kind is Kind.FAILED else ERROR, entry.description, entry.url)


# The status of a head without a result.
def _status_without_result(snapshot: Snapshot, pull_request: PullRequest, run_url: str) -> Status:
    if pull_request.is_fork:
        return Status(PENDING, "Not tested: the branch is in a fork")

    if pull_request.tests is TestsState.RED:
        return Status(ERROR, "Not tested: another test failed", f"{run_url}/{pull_request.tests_run}")

    if snapshot.is_in_test(pull_request.head):
        return in_test(run_url, snapshot.log(pull_request.head)[-1].run)

    if not pull_request.is_eligible:
        return Status(PENDING, "Not tested: the pull request is a draft")

    if snapshot.is_given_up(pull_request):
        return Status(ERROR, "Not tested: the job on the Mac failed or was canceled. Run it again",
            f"{run_url}/{pull_request.request.run}" if pull_request.request else "")

    return Status(PENDING, WAITING_TEXTS[pull_request.tests])


# The status of a head that the job of the run tests.
def in_test(run_url: str, run: int) -> Status:
    return Status(PENDING, "In test on a Mac", f"{run_url}/{run}")
