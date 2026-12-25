# How a Mac gets the browser publication of the head that it tests.
import time
from collections.abc import Callable
from pathlib import Path

from artifacts import PUBLICATION
from limits import PUBLICATION_MINUTES
from mac_hub import MacHub
from mark import Mark
from pull_request import PullRequest
from stopped import Stopped
from tests_state import TestsState

RETRY_SECONDS = 60


# Downloads the publication of the head's Tests run into the folder. Waits for it while that run goes on, no test of the
# head failed, on this Mac or in that run, and PUBLICATION_MINUTES have not passed. Raises Stopped without it. The
# function look gives the pull request as it is now, and has_failed tells whether a test failed on this Mac.
def fetch(hub: MacHub, look: Callable[[], PullRequest], has_failed: Callable[[], bool], folder: Path) -> None:
    pull_request = look()
    limit = time.monotonic() + PUBLICATION_MINUTES * 60

    while True:
        run = pull_request.tests_run
        # The run uploads the publication before it ends.
        has_ended = hub.has_ended(run)

        if hub.artifact(run, PUBLICATION) is not None:
            hub.download(run, PUBLICATION, folder)
            return

        if has_ended:
            raise Stopped(Mark.INCOMPLETE,
                f"Not tested: the Tests run holds no artifact {PUBLICATION}. Run all of its jobs again")

        if has_failed() or pull_request.tests is TestsState.RED:
            raise Stopped(Mark.LOST, "A test failed before the browser publication of the Tests run came")

        if time.monotonic() > limit:
            raise Stopped(Mark.LOST, "The browser publication of the Tests run did not come in time")

        time.sleep(RETRY_SECONDS)
        pull_request = look()