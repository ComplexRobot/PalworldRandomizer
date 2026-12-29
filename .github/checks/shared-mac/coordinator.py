# The one writer for all Macs: hands them the heads, takes their results, shows both and asks for Macs.
import time
from collections.abc import Mapping, Set

from board import NOT_NEEDED, RESULTS, Board, ended_macs, with_ended
from checks import print_warning
from commands import FAULTS
from coordinator_history import CoordinatorHistory
from coordinator_hub import CoordinatorHub
from coordinator_merges import CoordinatorMerges
from mac_run import MacRun
from mark import Mark
from pull_request import PullRequest
from result import SCRIPT_ENDED
from status import PENDING, SUCCESS, Status
from tests_state import TestsState

# The seconds between two looks at GitHub. A look takes two requests of the 1,000 that GitHub gives the tokens of all
# workflows of the repo per hour, and one more for each Mac, so 560 an hour with five Macs. One more follows for each
# new Mac.
LOOK_SECONDS = 45

# The seconds after the start of a request before the next one for the same head, longer than the start takes to appear
# in GitHub's lists and shorter than the 15 minutes after which GitHub drops a request.
ASK_SECONDS = 600

# The seconds after a test without a result in which no Mac is asked for again for the head, and the run that lost it
# does not get it. A repeated request keeps the ID of its run, so its Mac could never test the head without an end.
LOST_SECONDS = 1800

# The same seconds once that run has ended, so that its Mac cannot get the head again. They keep a lasting fault from
# taking one Mac right after the other.
ENDED_SECONDS = 300


# Works through the hub. All that it must know after its end stands in the statuses.
class Coordinator:
    # Takes the hub, the history and the merges of the heads and the ID of the coordinator's own run. Knows no run yet
    # that has a machine or is about to end.
    def __init__(self, hub: CoordinatorHub, history: CoordinatorHistory, merges: CoordinatorMerges, run: int) -> None:
        self._hub = hub
        self._history = history
        self._merges = merges
        self._address = f"{hub.run_url}/{run}"
        self._machines: set[int] = set()
        self._ending: set[int] = set()

    # Looks again and again until look returns that nothing is left to do, or until the end, in seconds since 1970. A
    # look that fails says nothing. Returns whether something may be left.
    def work(self, end: float) -> bool:
        while time.time() < end:
            try:
                if not self.look():
                    return False
            except FAULTS as failure:
                print_warning(f"A look at GitHub failed: {failure}")

            time.sleep(LOOK_SECONDS)

        return True

    # Takes what the Macs handed over, hands out the next heads, shows what changed and brings the requests for a Mac in
    # line. Returns whether a Mac works, a head waits for one or showed at the start that one tests it, or GitHub
    # refused a status, so that another look must follow.
    def look(self) -> bool:
        runs = self._hub.runs()
        macs = self._find_macs(runs)
        newest = {run.head: run for run in sorted(runs, key=lambda run: run.id)}
        heads = {each.head: each for each in self._hub.pull_requests()}
        seen = Board(heads, self._history.below(set(heads)))
        board = self._hand_out(self._leave_out(self._update(seen, macs, newest), newest), macs)
        is_shown = self._show(seen, board)
        self._ask(board, newest)
        self._cancel(board, runs, newest)
        return bool(macs or board.waiting()) or seen.has_test() or not is_shown

    # The IDs of the runs that have a Mac. A run that was canceled before it got one can still be in progress. Asks
    # GitHub only about those that had none at the last look.
    def _find_macs(self, runs: list[MacRun]) -> set[int]:
        in_progress = {run.id for run in runs if run.is_in_progress}

        # A repeated run has the ID of the one that ended.
        self._machines &= in_progress
        self._ending &= in_progress
        self._machines |= {run for run in in_progress - self._machines if self._hub.has_machine(run)}
        return set(self._machines)

    # The board after what happened to each head since its status was written.
    def _update(self, seen: Board, macs: Set[int], newest: Mapping[str, MacRun]) -> Board:
        board = seen

        for head, pull_request in seen.pull_requests.items():
            try:
                board = board.with_status(head, self._current(board, pull_request, macs, newest.get(head)))
            except FAULTS as failure:
                print_warning(f"#{pull_request.number} keeps its status, as a look at it failed: {failure}")

        return board

    # The board after each waiting head that needs no Mac got its result, whose address leads to the log of this run. A
    # head still gets a Mac when a person or the coordinator, and not a Tests run, started its newest request.
    def _leave_out(self, board: Board, newest: Mapping[str, MacRun]) -> Board:
        undecided = [each for head, each in board.pull_requests.items() if each.status.mark is Mark.WAITING
            and not (head in newest and newest[head].is_asked_for)]

        for head in self._merges.unneeded(undecided):
            board = board.with_status(head, Status(SUCCESS, NOT_NEEDED, self._address, Mark.PASSED))

        return board

    # The board after each Mac without a head got the next one.
    def _hand_out(self, board: Board, macs: Set[int]) -> Board:
        busy = {each.status.run for each in board.pull_requests.values() if each.status.mark is Mark.TESTING}

        for mac in sorted(macs - busy - self._ending):
            if waiting := board.waiting(mac):
                chosen = waiting[0]
                text = with_ended("In test on a Mac", ended_macs(chosen.status))
                board = board.with_status(chosen.head,
                    Status(PENDING, text, f"{self._hub.run_url}/{mac}", Mark.TESTING))

        return board

    # Shows each status that the board changed since the heads were seen. Shows a new decision that a head needs no Mac
    # also when the last one was the same, so that its time is later than that of the request which caused it. Returns
    # whether GitHub took them all. The next look finds the old status of the others and changes it again.
    def _show(self, seen: Board, board: Board) -> bool:
        is_shown = True

        for head, pull_request in board.pull_requests.items():
            status = board.shown(pull_request, self._hub.run_url)
            old = seen.pull_requests[head].status
            is_decided_anew = status.description == NOT_NEEDED and status.written != old.written

            if status != old or is_decided_anew:
                try:
                    self._hub.show(head, status)
                except FAULTS as failure:
                    print_warning(f"#{pull_request.number} keeps its status, as GitHub took no new one: {failure}")
                    is_shown = False

        return is_shown

    # Cancels each request for a Mac that no head needs. The next look repeats what GitHub refused.
    def _cancel(self, board: Board, runs: list[MacRun], newest: Mapping[str, MacRun]) -> None:
        needed = {newest[head].id for head, pull_request in board.pull_requests.items()
            if head in newest and board.needs_mac(pull_request)}

        for run in runs:
            if not run.is_in_progress and not run.has_ended and run.id not in needed:
                try:
                    self._hub.cancel(run.id)
                except FAULTS as failure:
                    print_warning(f"Run {run.id} still waits for a Mac that no head needs: {failure}")

    # The status of the pull request after what happened since it was written.
    def _current(self, board: Board, pull_request: PullRequest, macs: Set[int], request: MacRun | None) -> Status:
        status = pull_request.status

        if status.mark in RESULTS:
            return Status() if is_outdated(pull_request, request) else status

        if status.mark is Mark.LOST:
            return Status(PENDING, status.description) if self._is_free(status, macs) else status

        if status.mark is not Mark.TESTING:
            return status

        # The Mac hands its result over before its run ends.
        has_ended = self._has_ended(status.run, macs)
        handed = self._hub.result(pull_request)

        if handed is not None:
            return self._take(pull_request, *handed)

        if has_ended:
            return without_end(status, status.address)

        return status if board.needs_mac(pull_request) else Status()

    # Whether every Mac may test the head again whose last test gave no result, as the status says.
    def _is_free(self, status: Status, macs: Set[int]) -> bool:
        seconds = time.time() - status.written
        return seconds > LOST_SECONDS or seconds > ENDED_SECONDS and self._has_ended(status.run, macs)

    # Whether the run ended. Asks GitHub only about one without a Mac.
    def _has_ended(self, run: int, macs: Set[int]) -> bool:
        return run not in macs and self._hub.has_ended(run)

    # The status that follows from the result which the Mac handed over for the pull request. Notes when the Mac takes
    # no further head, and prints how long it had this one.
    def _take(self, pull_request: PullRequest, result: Status, is_last: bool) -> Status:
        status = pull_request.status
        minutes = (time.time() - status.written) / 60
        print(f"The Mac of run {status.run} had #{pull_request.number} for {minutes:.0f} minutes", flush=True)

        if is_last:
            self._ending.add(status.run)

        has_script_ended = result.mark is Mark.LOST and result.description == SCRIPT_ENDED
        return without_end(status, result.address) if has_script_ended else result

    # Asks for a Mac for each head that waits and whose last request ended without a result for it. The next look
    # repeats what GitHub refused.
    def _ask(self, board: Board, newest: Mapping[str, MacRun]) -> None:
        for pull_request in board.waiting():
            request = newest.get(pull_request.head)
            since = (request.started if request is not None else pull_request.tests_changed) + ASK_SECONDS
            needs_request = pull_request.status.mark is not Mark.LOST and (request is None or request.has_ended)

            if needs_request and time.time() > since:
                try:
                    self._hub.ask(pull_request.head, request)
                except FAULTS as failure:
                    print_warning(f"#{pull_request.number} still waits for a Mac without a request: {failure}")


# What follows the status of a head whose Mac or script ended during the test: another Mac may test it, however many
# ended before. The text counts them, so that everybody sees a head that ends each Mac.
def without_end(status: Status, address: str) -> Status:
    return Status(PENDING, with_ended("", ended_macs(status) + 1), address, Mark.LOST)


# Whether the pull request with a result needs a new one: a person or the coordinator asked for a Mac since, it needed
# none and any request started since, or it lacked something and its Tests run ended green since. A pull request can
# need a Mac after its base changed, and closing and reopening it starts a Tests run, which brings such a request.
def is_outdated(pull_request: PullRequest, request: MacRun | None) -> bool:
    written = pull_request.status.written
    is_newer = request is not None and request.started > written
    is_asked = is_newer and (request.is_asked_for or pull_request.status.description == NOT_NEEDED)
    has_new_tests = pull_request.tests is TestsState.GREEN and pull_request.tests_changed > written
    return is_asked or pull_request.status.mark is Mark.INCOMPLETE and has_new_tests