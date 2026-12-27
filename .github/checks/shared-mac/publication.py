# How a Mac gets the browser publication of the head that it tests, and what belongs to it.
import time
from collections.abc import Callable
from pathlib import Path

from artifacts import BASE_COMMIT, PAGE_REPORT_SCRIPTS, PUBLICATION
from checks import ENCODING
from limits import PUBLICATION_MINUTES
from mac_hub import MacHub
from mark import Mark
from pull_request import PullRequest
from stopped import Stopped
from tests_state import TestsState

RETRY_SECONDS = 60

# More characters than the name of a commit has.
MOST_CHARACTERS = 100


# Waits for the publication of the head's Tests run while that run goes on, no test of the head failed, on this Mac or
# in that run, and PUBLICATION_MINUTES have not passed. Returns the ID of the run, and raises Stopped without a
# publication. The function look gives the pull request as it is now, and has_failed tells whether a test failed on this
# Mac.
def wait(hub: MacHub, look: Callable[[], PullRequest], has_failed: Callable[[], bool]) -> int:
    pull_request = look()
    limit = time.monotonic() + PUBLICATION_MINUTES * 60

    while True:
        run = pull_request.tests_run
        # The run uploads the publication before it ends.
        has_ended = hub.has_ended(run)

        if hub.artifact(run, PUBLICATION) is not None:
            return run

        if has_ended:
            raise Stopped(Mark.INCOMPLETE,
                f"Not tested: the Tests run holds no artifact {PUBLICATION}. Run all of its jobs again")

        if has_failed() or pull_request.tests is TestsState.RED:
            raise Stopped(Mark.LOST, "A test failed before the browser publication of the Tests run came")

        if time.monotonic() > limit:
            raise Stopped(Mark.LOST, "The browser publication of the Tests run did not come in time")

        time.sleep(RETRY_SECONDS)
        pull_request = look()


# Downloads the page report scripts of the Tests run into the folder, and returns what the run names as the commit of
# the base branch into which GitHub merged the head for it, or None for a run that began before tests.yml named one. The
# run executes the code of the pull request, so the name can be any text.
def fetch_scripts(hub: MacHub, run: int, folder: Path) -> str | None:
    if hub.artifact(run, PAGE_REPORT_SCRIPTS) is None:
        return None

    hub.download(run, PAGE_REPORT_SCRIPTS, folder)
    name = folder / BASE_COMMIT

    if not name.is_file():
        return None

    with open(name, encoding=ENCODING, errors="replace") as file:
        return file.read(MOST_CHARACTERS).strip()