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
    result = snapshot.result(pull_request.head)
    failed = snapshot.failed_below(pull_request.head)

    if result is not None and result.kind is Kind.FAILED:
        return Status("failure", result.description, result.url)

    if failed is not None:
        return Status(ERROR, f"Contains the head of #{failed}, which failed on macOS", result.url if result else "")

    if result is None:
        return _status_without_result(snapshot, pull_request, run_url)

    if result.kind is Kind.INCOMPLETE:
        return Status(ERROR, result.description, result.url)

    lower = snapshot.untested_below(pull_request.head)
    return (Status(PENDING, f"Passed. Waits for #{lower[0].number}, whose head it contains", result.url) if lower
        else Status("success", result.description, result.url))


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

    tries = snapshot.lost_tries(pull_request.head)
    lost = f". Tries without a result: {tries}" if tries else ""
    return Status(PENDING, f"{WAITING_TEXTS[pull_request.tests]}{lost}")


# The status of a head that the job of the run tests.
def in_test(run_url: str, run: int) -> Status:
    return Status(PENDING, "In test on a Mac", f"{run_url}/{run}")