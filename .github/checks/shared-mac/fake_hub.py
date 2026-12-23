# A stand-in for GitHub and the Macs in the cases of the shared Mac.
import random
import threading
import time
from collections.abc import Callable
from dataclasses import replace

from entry import Entry
from kind import Kind
from mac_request import CANCELED, COMPLETED, QUEUED, SUCCESS, MacRequest
from pull_request import PullRequest
from snapshot import Snapshot
from status import Status
from task import Task

IN_PROGRESS = "in_progress"

# The longest time in seconds that an answer takes, so that jobs that look at the same moment write in any order.
DELAY_SECONDS = 0.002


# A result as a Mac hands it over.
def result_of(kind: Kind, description: str = "text") -> Entry:
    return Entry(kind, 0, 0, 0, description, "https://log")


# Holds what the scripts read and write. Several threads may use it at once. Contains names the numbers of the pull
# requests whose heads each number contains. With has_claims false, a second entry at a place replaces the first, as
# when jobs read and then write. The function mac gives the result of each task that a Mac gets, or None.
class FakeHub:
    run_url = "https://runs"

    def __init__(self, pull_requests: list[PullRequest], contains: dict[int, list[int]] | None = None,
        has_claims: bool = True) -> None:
        self.pull_requests = {found.number: found for found in pull_requests}
        self.log_entries: dict[str, list[Entry]] = {}
        self.live_jobs: set[tuple[int, int]] = set()
        self.canceled: list[int] = []
        self.asked: list[str] = []
        self.tested: list[int] = []
        self.other_waiting_runs: set[int] = set()
        self.mac: Callable[[Task], Entry | None] = lambda _: result_of(Kind.PASSED)
        self._contains = contains or {}
        self._has_claims = has_claims
        self._lock = threading.Lock()

    # What the stand-in holds now.
    def snapshot(self) -> Snapshot:
        with self._lock:
            found = tuple(self.pull_requests.values())
            logs = {name: tuple(entries) for name, entries in self.log_entries.items()}
            below = {upper.head: tuple(self.pull_requests[number] for number in self._contains.get(upper.number, []))
                for upper in found}
            waiting = {upper.request.run for upper in found if upper.request and upper.request.is_waiting}
            live_jobs = frozenset(self.live_jobs)

        time.sleep(random.uniform(0, DELAY_SECONDS))
        return Snapshot(found, logs, below, live_jobs, frozenset(waiting | self.other_waiting_runs))

    # The same as snapshot, whatever the task is.
    def look(self, _: Task, __: list[tuple[int, str]]) -> Snapshot:
        return self.snapshot()

    # The logs as they are now.
    def logs(self) -> dict[str, tuple[Entry, ...]]:
        return dict(self.snapshot().logs)

    # The result of the task from the Mac, whose number counts as tested when it gives one.
    def result(self, task: Task) -> Entry | None:
        found = self.mac(task)

        if found is not None:
            self.tested.append(task.entry.number)

        return found

    # Writes the entry when the place is free, and returns whether it did.
    def append(self, name: str, place: int, entry: Entry) -> bool:
        with self._lock:
            entries = self.log_entries.setdefault(name, [])

            if len(entries) >= place and self._has_claims:
                return False

            entries[place - 1:] = [entry]
            return True

    # Shows the status at the head.
    def show(self, head: str, status: Status) -> None:
        self._change(head, shown=status)

    # Cancels the run.
    def cancel(self, run: int) -> None:
        self.canceled.append(run)
        self.other_waiting_runs.discard(run)

        for found in list(self.pull_requests.values()):
            if found.request and found.request.run == run:
                self._change(found.head, request=MacRequest(run, COMPLETED, CANCELED))

    # Runs the ended request of the head again.
    def ask(self, head: str, request: MacRequest) -> None:
        self.asked.append(head)
        self._change(head, request=MacRequest(request.run, QUEUED))

    # Ends the job, with the conclusion of its run.
    def end(self, job: tuple[int, int], conclusion: str = SUCCESS) -> None:
        self.live_jobs.discard(job)

        for found in list(self.pull_requests.values()):
            if found.request and found.request.run == job[0]:
                self._change(found.head, request=MacRequest(job[0], COMPLETED, conclusion))

    # Gives the pull request with the head other fields.
    def _change(self, head: str, **fields: object) -> None:
        with self._lock:
            for number, found in self.pull_requests.items():
                if found.head == head:
                    self.pull_requests[number] = replace(found, **fields)