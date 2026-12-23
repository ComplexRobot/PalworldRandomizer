# The one writer for all Macs: hands them the heads, takes their results, shows both and asks for Macs.
import subprocess
import time

from board import RESULTS, Board
from mac_run import MacRun
from mark import Mark
from pull_request import PullRequest
from status import PENDING, Status
from tests_state import TestsState

# The seconds between two looks at GitHub. A look takes two requests of the 1,000 that GitHub gives the tokens of all
# workflows of the repo per hour, and one more for each Mac, so 560 an hour with five Macs.
LOOK_SECONDS = 45

# The seconds after the start of a request before the next one for the same head, longer than the start takes to appear
# in GitHub's lists and shorter than the 15 minutes after which GitHub drops a request.
ASK_SECONDS = 600

# The seconds before a Mac is asked for again for a head for which one gave no result.
LOST_SECONDS = 1800


# Works through the hub. All that it must know after its end stands in the statuses.
class Coordinator:
    def __init__(self, hub) -> None:
        self._hub = hub
        self._ending: set[int] = set()

    # Looks again and again while a Mac works. A look that fails says nothing. Returns whether a Mac still works at the
    # end, in seconds since 1970.
    def work(self, end: float) -> bool:
        while time.time() < end:
            try:
                if not self.look():
                    return False
            except (subprocess.SubprocessError, OSError) as failure:
                print(f"::warning::A look at GitHub failed: {failure}", flush=True)

            time.sleep(LOOK_SECONDS)

        return True

    # Takes what the Macs handed over, hands out the next heads, shows what changed and brings the requests for a Mac in
    # line. Returns whether a Mac works.
    def look(self) -> bool:
        runs = self._hub.runs()
        macs = {run.id for run in runs if run.has_mac}
        newest = {run.head: run for run in sorted(runs, key=lambda run: run.id)}
        seen = self._hub.board()
        board = seen

        for head, found in seen.pull_requests.items():
            board = board.with_status(head, self._current(board, found, macs, newest.get(head)))

        busy = {found.status.run for found in board.pull_requests.values() if found.status.mark is Mark.TESTING}

        for mac in sorted(macs - busy - self._ending):
            if waiting := board.waiting(mac):
                board = board.with_status(waiting[0].head,
                    Status(PENDING, "In test on a Mac", f"{self._hub.run_url}/{mac}", Mark.TESTING))

        for head, found in board.pull_requests.items():
            status = board.shown(found, self._hub.run_url)

            if status != seen.pull_requests[head].status:
                self._hub.show(head, status)

        self._ask(board, newest)
        needed = {newest[head].id for head, found in board.pull_requests.items()
            if head in newest and board.needs_mac(found)}

        for run in runs:
            if not run.has_mac and not run.has_ended and run.id not in needed:
                self._hub.cancel(run.id)

        return bool(macs)

    # The status of the pull request after what happened since it was written.
    def _current(self, board: Board, found: PullRequest, macs: set[int], request: MacRun | None) -> Status:
        status = found.status

        if status.mark in RESULTS:
            return Status() if is_outdated(found, request) else status

        if status.mark is not Mark.TESTING:
            return status

        # The Mac hands its result over before its run ends.
        has_ended = status.run not in macs and self._hub.has_ended(status.run)
        handed = self._hub.result(found)

        if handed is not None:
            result, is_last = handed

            if is_last:
                self._ending.add(status.run)

            return result

        if has_ended:
            return Status(PENDING, "", status.address, Mark.LOST)

        return status if board.needs_mac(found) else Status()

    # Asks for a Mac for each head that waits and whose last request ended without a result for it.
    def _ask(self, board: Board, newest: dict[str, MacRun]) -> None:
        for found in board.waiting():
            request = newest.get(found.head)
            since = (request.started if request is not None else found.tests_changed) + ASK_SECONDS

            if found.status.mark is Mark.LOST:
                since = max(since, found.status.written + LOST_SECONDS)

            if (request is None or request.has_ended) and time.time() > since:
                self._hub.ask(found.head, request)


# Whether the pull request with a result needs a new one: somebody asked for a Mac since, or it lacked something and its
# Tests run ended green since.
def is_outdated(found: PullRequest, request: MacRun | None) -> bool:
    written = found.status.written
    is_asked = request is not None and request.is_asked_for and request.started > written
    has_new_tests = found.tests is TestsState.GREEN and found.tests_changed > written
    return is_asked or found.status.mark is Mark.INCOMPLETE and has_new_tests