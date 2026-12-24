# The one writer for all Macs: hands them the heads, takes their results, shows both and asks for Macs.
import subprocess
import time

from board import RESULTS, Board, ended_macs, with_ended
from mac_run import MacRun
from mark import Mark
from pull_request import PullRequest
from status import ERROR, PENDING, Status
from tests_state import TestsState

# The seconds between two looks at GitHub. A look takes two requests of the 1,000 that GitHub gives the tokens of all
# workflows of the repo per hour, and one more for each Mac, so 560 an hour with five Macs. Each time a Mac gets a head,
# up to one more follows for each head that waits.
LOOK_SECONDS = 45

# The seconds after the start of a request before the next one for the same head, longer than the start takes to appear
# in GitHub's lists and shorter than the 15 minutes after which GitHub drops a request.
ASK_SECONDS = 600

# The seconds after a test without a result in which no Mac is asked for again for the head, and the run that lost it
# does not get it. A repeated request keeps the ID of its run, so its Mac could never test the head without an end.
LOST_SECONDS = 1800

# The Macs in a row that may end during the test of a head before no further one gets it.
MOST_ENDED_MACS = 3

# What a Mac hands over when a head ended the script that runs its tests, as test_head.py writes it.
SCRIPT_ENDED = "The script that runs the tests ended early"

# The artifact of the Tests run for which a Mac waits in the middle of a test, as test_head.py names it.
PUBLICATION = "browser-publication"


# Works through the hub. All that it must know after its end stands in the statuses.
class Coordinator:
    def __init__(self, hub) -> None:
        self._hub = hub
        self._ending: set[int] = set()

    # Looks again and again until look returns that nothing is left to do. A look that fails says nothing. Returns
    # whether something is left at the end, in seconds since 1970.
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
    # line. Returns whether a Mac works or a head waits for something that starts no coordinator: the end of a pause, or
    # a Mac for a run that is not heard.
    def look(self) -> bool:
        runs = self._hub.runs()
        macs = {run.id for run in runs if run.has_mac}
        newest = {run.head: run for run in sorted(runs, key=lambda run: run.id)}
        seen = self._hub.board()
        board = seen

        # A repeated run has the ID of the one that ended.
        self._ending &= macs

        for head, found in seen.pull_requests.items():
            try:
                board = board.with_status(head, self._current(board, found, macs, newest.get(head)))
            except (subprocess.SubprocessError, OSError) as failure:
                print(f"::warning::#{found.number} keeps its status, as a look at it failed: {failure}", flush=True)

        busy = {found.status.run for found in board.pull_requests.values() if found.status.mark is Mark.TESTING}

        for mac in sorted(macs - busy - self._ending):
            if waiting := board.waiting(mac):
                found = self._choose(waiting, mac)
                text = with_ended("In test on a Mac", ended_macs(found.status))
                board = board.with_status(found.head,
                    Status(PENDING, text, f"{self._hub.run_url}/{mac}", Mark.TESTING))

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

        return bool(macs) or not all(is_awaited(newest.get(found.head)) for found in board.waiting())

    # The first of the waiting pull requests that the Mac of the run can test without a pause, or the first of all when
    # each would make it wait.
    def _choose(self, waiting: list[PullRequest], mac: int) -> PullRequest:
        found = next((each for each in waiting if self._is_ready(each)), None)

        if found is not None:
            return found

        print(f"The Mac of run {mac} gets #{waiting[0].number} and may wait for the {PUBLICATION} of Tests run "
            f"{waiting[0].tests_run}, because no head that waits has one", flush=True)
        return waiting[0]

    # Whether a Mac can test the pull request without a pause. An error counts as no.
    def _is_ready(self, found: PullRequest) -> bool:
        try:
            return (found.tests is TestsState.GREEN
                or self._hub.artifact(found.tests_run, PUBLICATION) is not None)
        except (subprocess.SubprocessError, OSError) as failure:
            print(f"::warning::The look for the {PUBLICATION} of #{found.number} failed: {failure}", flush=True)
            return False

    # The status of the pull request after what happened since it was written.
    def _current(self, board: Board, found: PullRequest, macs: set[int], request: MacRun | None) -> Status:
        status = found.status

        if status.mark in RESULTS:
            return Status() if is_outdated(found, request) else status

        if status.mark is Mark.LOST and time.time() > status.written + LOST_SECONDS:
            return Status(PENDING, status.description)

        if status.mark is not Mark.TESTING:
            return status

        # The Mac hands its result over before its run ends.
        has_ended = status.run not in macs and self._hub.has_ended(status.run)
        handed = self._hub.result(found)

        if handed is not None:
            result, is_last = handed
            minutes = (time.time() - status.written) / 60
            print(f"The Mac of run {status.run} had #{found.number} for {minutes:.0f} minutes", flush=True)

            if is_last:
                self._ending.add(status.run)

            if result.mark is not Mark.LOST or result.description != SCRIPT_ENDED:
                return result

            return without_end(status, result.address)

        if has_ended:
            return without_end(status, status.address)

        return status if board.needs_mac(found) else Status()

    # Asks for a Mac for each head that waits and whose last request ended without a result for it.
    def _ask(self, board: Board, newest: dict[str, MacRun]) -> None:
        for found in board.waiting():
            request = newest.get(found.head)
            since = (request.started if request is not None else found.tests_changed) + ASK_SECONDS
            is_free = found.status.mark is not Mark.LOST and (request is None or request.has_ended)

            if is_free and time.time() > since:
                self._hub.ask(found.head, request)


# Whether the request waits for a Mac and its start or its end starts the coordinator.
def is_awaited(request: MacRun | None) -> bool:
    return request is not None and not request.has_ended and request.is_heard


# What follows the status of a head whose Mac or script ended during the test: another Mac may test it, or none after
# MOST_ENDED_MACS in a row, until somebody asks for one or its Tests run ends green again.
def without_end(status: Status, address: str) -> Status:
    count = ended_macs(status) + 1

    if count < MOST_ENDED_MACS:
        return Status(PENDING, with_ended("", count), address, Mark.LOST)

    text = f"Not tested: {count} Macs in a row ended during its test. Start Mac tests by hand for another try"
    return Status(ERROR, text, address, Mark.INCOMPLETE)


# Whether the pull request with a result needs a new one: somebody asked for a Mac since, or it lacked something and its
# Tests run ended green since.
def is_outdated(found: PullRequest, request: MacRun | None) -> bool:
    written = found.status.written
    is_asked = request is not None and request.is_asked_for and request.started > written
    has_new_tests = found.tests is TestsState.GREEN and found.tests_changed > written
    return is_asked or found.status.mark is Mark.INCOMPLETE and has_new_tests