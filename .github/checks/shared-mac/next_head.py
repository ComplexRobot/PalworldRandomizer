# How a Mac gets its next head from the coordinator.
import subprocess
import time

import context
from pull_request import PullRequest
from status import ERROR

# A look takes 2 of the 1,000 points that GitHub gives the tokens of all workflows of the repo per hour.
POLL_SECONDS = 20


# Whether no time is left for one more test on this Mac.
def is_late() -> bool:
    return time.time() - context.STATE.stat().st_mtime > context.LAST_START_MINUTES * 60


# The pull request that the coordinator hands to the Mac of the run after the test with the name in tested. None when no
# head waits, when no time is left, and after the seconds in which GitHub answered without a head, because no
# coordinator works then.
def wait(hub, run: int, tested: str, seconds: float) -> PullRequest | None:
    limit = time.monotonic() + seconds

    while time.monotonic() < limit and not is_late():
        try:
            found = hub.pull_requests()
        except subprocess.SubprocessError as failure:
            print(f"::warning::GitHub did not answer: {failure}", flush=True)
            limit = time.monotonic() + seconds
            continue

        handed = next((each for each in found if each.is_tested_by(run) and each.test_name != tested), None)

        if handed is not None:
            return handed

        if not any(each.is_open_to(run) and each.status.state != ERROR for each in found):
            print("No head waits for this Mac.")
            return None

        time.sleep(POLL_SECONDS)

    print("No time is left for a test, or no coordinator handed over a head.")
    return None