# A stand-in for GitHub in the cases of the shared Mac.
import random
import threading
import time
from dataclasses import replace

from entry import Entry
from kind import Kind
from mac_request import COMPLETED, QUEUED, SUCCESS, WITHDRAWN, MacRequest
from pull_request import PullRequest
from snapshot import Snapshot
from status import Status

IN_PROGRESS = "in_progress"

# The longest time in seconds that an answer takes, so that jobs that look at the same moment write in any order.
DELAY_SECONDS = 0.002


# Holds what the scripts read and write. Several threads may use it at once. Contains names the numbers of the pull
# requests whose heads each number contains. With has_claims false, a second entry at a place replaces the first, as
# when jobs read and then write.
class FakeHub:
    run_url = "https://runs"

    def __init__(self, pull_requests: list[PullRequest], contains: dict[int, list[int]] | None = None,
        has_claims: bool = True) -> None:
        self.pull_requests = {found.number: found for found in pull_requests}
        self.logs: dict[str, list[Entry]] = {}
        self.ended_jobs: set[tuple[int, int]] = set()
        self.canceled: list[int] = []
        self.asked: list[str] = []
        self.other_waiting_runs: set[int] = set()
        self._contains = contains or {}
        self._has_claims = has_claims
        self._lock = threading.Lock()

    # What the stand-in holds now.
    def snapshot(self) -> Snapshot:
        with self._lock:
            found = tuple(self.pull_requests.values())
            logs = {head: tuple(entries) for head, entries in self.logs.items()}
            below = {upper.head: tuple(self.pull_requests[number] for number in self._contains.get(upper.number, []))
                for upper in found}
            live_jobs = frozenset(entries[-1].job for entries in logs.values() if entries[-1].kind is Kind.TAKEN
                and entries[-1].job not in self.ended_jobs)
            waiting = {upper.request.run for upper in found if upper.request and upper.request.is_waiting}

        time.sleep(random.uniform(0, DELAY_SECONDS))
        return Snapshot(found, logs, below, live_jobs, frozenset(waiting | self.other_waiting_runs))

    # Writes the entry when the place is free, and returns whether it did.
    def append(self, head: str, place: int, entry: Entry) -> bool:
        with self._lock:
            entries = self.logs.setdefault(head, [])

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
                self._change(found.head, request=MacRequest(run, COMPLETED, WITHDRAWN))

    # Makes a request for the head that waits.
    def ask(self, head: str, request: MacRequest | None) -> None:
        self.asked.append(head)
        self._change(head, request=MacRequest(request.run if request else 1000, QUEUED))

    # Ends the job, with the conclusion of its run.
    def end(self, job: tuple[int, int], conclusion: str = SUCCESS) -> None:
        self.ended_jobs.add(job)

        for found in list(self.pull_requests.values()):
            if found.request and found.request.run == job[0]:
                self._change(found.head, request=MacRequest(job[0], COMPLETED, conclusion))

    # Gives the pull request with the head other fields.
    def _change(self, head: str, **fields: object) -> None:
        with self._lock:
            for number, found in self.pull_requests.items():
                if found.head == head:
                    self.pull_requests[number] = replace(found, **fields)
