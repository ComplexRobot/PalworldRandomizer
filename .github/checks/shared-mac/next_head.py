# How a Mac gets its next head from the coordinator.
import subprocess
import time

import folders
from board import RESULTS
from checks import print_warning
from limits import LAST_START_MINUTES
from mac_hub import MacHub
from mark import Mark
from pull_request import PullRequest
from status import ERROR

# A look takes about 3 of the 1,000 points that GitHub gives the tokens of all workflows of the repo per hour.
POLL_SECONDS = 20


# Whether no time is left for one more test on this Mac. A Mac that noted no state yet has just started.
def is_late() -> bool:
    return folders.STATE.exists() and time.time() - folders.STATE.stat().st_mtime > LAST_START_MINUTES * 60


# The one of the pull requests that the coordinator handed to the Mac of the run after its last test, or None.
def handed(pull_requests: list[PullRequest], run: int, last_test: str) -> PullRequest | None:
    return next((each for each in pull_requests if each.is_tested_by(run) and each.test_name != last_test), None)


# Whether a person or the coordinator asked for the Mac of the run after the result of its head, which the next look of
# the coordinator takes away. A head that passed and contains a failed one gets no Mac even then.
def is_asked_again(hub: MacHub, pull_requests: list[PullRequest], run: int) -> bool:
    results = {each.head: each.status.written for each in pull_requests if each.is_testable
        and each.status.mark in RESULTS and (each.status.mark, each.status.state) != (Mark.PASSED, ERROR)}

    if not results:
        return False

    request = hub.run(run)
    return request.is_asked_for and request.head in results and request.started > results[request.head]


# Whether the coordinator may hand one of the pull requests to the Mac of the run.
def may_follow(hub: MacHub, pull_requests: list[PullRequest], run: int) -> bool:
    return (any(each.is_open_to(run) and each.status.state != ERROR for each in pull_requests)
        or is_asked_again(hub, pull_requests, run))


# Whether it is worth cleaning the Mac of the run, because time is left and a head waits. An outage of GitHub says
# nothing, so the Mac then goes on.
def is_offered(hub: MacHub, run: int, last_test: str) -> bool:
    if is_late():
        print("No time is left for a test.")
        return False

    try:
        pull_requests = hub.pull_requests()

        if handed(pull_requests, run, last_test) is not None or may_follow(hub, pull_requests, run):
            return True
    except subprocess.SubprocessError as failure:
        print_warning(f"GitHub did not answer: {failure}")
        return True

    print("No head waits for this Mac.")
    return False


# The pull request that the coordinator hands to the Mac of the run after its last test. None when no head waits, when
# no time is left, and after the seconds in which GitHub answered without a head, because no coordinator works then.
def wait(hub: MacHub, run: int, last_test: str, seconds: float) -> PullRequest | None:
    limit = time.monotonic() + seconds

    while time.monotonic() < limit and not is_late():
        try:
            pull_requests = hub.pull_requests()
            pull_request = handed(pull_requests, run, last_test)
            is_over = pull_request is None and not may_follow(hub, pull_requests, run)
        except subprocess.SubprocessError as failure:
            print_warning(f"GitHub did not answer: {failure}")
            limit = time.monotonic() + seconds
            continue

        if pull_request is not None:
            return pull_request

        if is_over:
            print("No head waits for this Mac.")
            return None

        time.sleep(POLL_SECONDS)

    print("No time is left for a test, or no coordinator handed over a head.")
    return None