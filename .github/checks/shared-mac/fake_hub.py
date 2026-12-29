# The stand-in for GitHub on which the cases of the coordinator and of the hand-over to a Mac run.
import subprocess
import time
from dataclasses import replace

from coordinator import Coordinator
from coordinator_history import CoordinatorHistory
from coordinator_hub import CoordinatorHub
from coordinator_merges import CoordinatorMerges
from mac_run import COMPLETED, IN_PROGRESS, MacRun
from mark import Mark
from pull_request import PullRequest
from result import read_result, write_result
from status import Status
from tests_state import TestsState

QUEUED = "queued"
COORDINATOR_RUN = 9

# The state and the text that a head shows after it passed, after it failed and while it waits.
GREEN = ("success", "Passed")
RED = ("failure", "failed")
WAITING = ("pending", "Waits for a Mac")

# The error of a request at which GitHub failed.
OUTAGE = subprocess.CalledProcessError(1, "gh", "", "HTTP 502")


# Holds what the coordinator and the Macs read and write. Contains names the numbers of the pull requests whose heads
# each number contains.
class FakeHub(CoordinatorHub, CoordinatorHistory, CoordinatorMerges):
    run_url = "https://github.com/owner/repo/actions/runs"

    # Holds the pull requests and no run.
    def __init__(self, *pull_requests: PullRequest, contains: dict[int, set[int]] | None = None) -> None:
        self.heads = {each.head: each for each in pull_requests}
        self.mac_runs: dict[int, MacRun] = {}
        self.machines: set[int] = set()
        self.results: dict[str, tuple[Mark, bool, str]] = {}
        self.shown: list[tuple[str, Status]] = []
        self.canceled: list[int] = []
        self.asked: list[str] = []
        self._left_out: set[int] = set()
        self._contains = contains or {}

    # A coordinator that has not looked yet.
    def coordinator(self) -> Coordinator:
        return Coordinator(self, self, self, COORDINATOR_RUN)

    # Adds the Macs of the runs, lets a new coordinator look once and returns it.
    def start(self, *runs: int) -> Coordinator:
        self.add_macs(*runs)
        macs = self.coordinator()
        macs.look()
        return macs

    # Adds a run that asks for a Mac for the pull request, which is as old as the seconds say, and returns its ID.
    def request(self, number: int, status: str = QUEUED, age: float = 0, is_asked_for: bool = False) -> int:
        run = 100 + len(self.mac_runs)
        self.mac_runs[run] = MacRun(run, f"head{number}", status, time.time() - age, is_asked_for)
        return run

    # Adds the Macs of the runs.
    def add_macs(self, *runs: int) -> None:
        self.mac_runs |= {run: replace(self.mac_runs.get(run, MacRun(run, "", IN_PROGRESS, 0)), status=IN_PROGRESS)
            for run in runs}
        self.machines |= set(runs)

    # Makes the pull requests with the numbers the only ones that need no Mac.
    def leave_out(self, *numbers: int) -> None:
        self._left_out = set(numbers)

    # Ends the run.
    def end(self, run: int) -> None:
        self.mac_runs[run] = replace(self.mac_runs[run], status=COMPLETED)

    # Changes the pull request with the number.
    def change(self, number: int, **fields: object) -> None:
        self.heads[f"head{number}"] = replace(self.heads[f"head{number}"], **fields)

    # What the pull request with the number shows: the state and the text.
    def text(self, number: int) -> tuple[str, str]:
        status = self.heads[f"head{number}"].status
        return status.state, status.description

    # The number of the pull request that the Mac of the run tests, or None.
    def tested_by(self, run: int) -> int | None:
        return next((each.number for each in self.heads.values() if each.is_tested_by(run)), None)

    # Lets the Mac of the run hand over the result of the head that it tests.
    def hand_over(self, run: int, mark: Mark = Mark.PASSED, is_last: bool = False, text: str = "") -> None:
        self.results[f"head{self.tested_by(run)}"] = mark, is_last, text or mark.value

    # Hands over the result and lets the coordinator look.
    def finish(self, macs: Coordinator, run: int, mark: Mark = Mark.PASSED, **fields: object) -> None:
        self.hand_over(run, mark, **fields)
        macs.look()

    # Makes the status of the pull request as old as the seconds say.
    def age_status(self, number: int, seconds: float) -> None:
        self.change(number, status=replace(self.heads[f"head{number}"].status, written=time.time() - seconds))

    # The others of the heads that each one contains, as History gives them.
    def below(self, heads: set[str]) -> dict[str, set[str]]:
        return {head: {f"head{number}" for number in self._contains.get(self.heads[head].number, ())} for head in heads}

    # The heads of the pull requests that need no Mac, as Merges gives them.
    def unneeded(self, pull_requests: list[PullRequest]) -> list[str]:
        return [each.head for each in pull_requests if each.number in self._left_out]

    # The run with the ID, as MacHub gives it.
    def run(self, run: int) -> MacRun:
        return self.mac_runs[run]

    # The rest are the methods of CoordinatorHub.
    def runs(self) -> list[MacRun]:
        return list(self.mac_runs.values())

    # The open pull requests.
    def pull_requests(self) -> list[PullRequest]:
        return list(self.heads.values())

    # Whether the run got a Mac.
    def has_machine(self, run: int) -> bool:
        return run in self.machines

    # Whether the run has ended.
    def has_ended(self, run: int) -> bool:
        return self.mac_runs[run].has_ended

    # What a Mac handed over for the pull request, or None. Each result comes once.
    def result(self, pull_request: PullRequest) -> tuple[Status, bool] | None:
        handed = self.results.pop(pull_request.head, None)
        address = f"{self.run_url}/{pull_request.status.run}/artifacts/1"
        return read_result(write_result(handed[0], handed[2], handed[1]), address) if handed else None

    # Gives the head the status, and keeps it in shown.
    def show(self, head: str, status: Status) -> None:
        self.shown.append((head, status))
        self.heads[head] = replace(self.heads[head], status=Status.read(status.state, status.description, status.url,
            time.time()))

    # Ends the run, and keeps it in canceled.
    def cancel(self, run: int) -> None:
        self.canceled.append(run)
        self.end(run)

    # Keeps the head in asked.
    def ask(self, head: str, request: MacRun | None) -> None:
        self.asked.append(head)


# The pull request with the number.
def waiting(number: int, tests: TestsState = TestsState.GREEN, **fields: object) -> PullRequest:
    return PullRequest(number, f"head{number}", "main", number, **{"tests": tests, "tests_changed": 0,
        "status": Status(), **fields})


# Lets the Mac of the run test every head that it gets, and returns their numbers in order. Those in failing fail.
def work(hub: FakeHub, run: int, failing: tuple[int, ...] = ()) -> list[int]:
    macs = hub.start(run)
    numbers = []

    while (number := hub.tested_by(run)) is not None:
        numbers.append(number)
        hub.finish(macs, run, Mark.FAILED if number in failing else Mark.PASSED)

    hub.end(run)
    return numbers