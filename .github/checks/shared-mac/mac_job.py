# The work of one job that has a Mac: takes heads from the list that all such jobs share and writes their results.
import time
from dataclasses import replace

from display import in_test
from entry import Entry
from kind import Kind
from pull_request import PullRequest
from settle import contains_failed, settle


# One job, named by its run and attempt.
class MacJob:
    # Works through the hub until the time in seconds since 1970 after which no test may start.
    def __init__(self, hub, job: tuple[int, int], last_start: float) -> None:
        self._hub = hub
        self._job = job
        self._last_start = last_start

    # Takes the first pull request that waits, and returns it with the place of the entry in the log of its head and the
    # pull requests below it. Returns None when none waits or no time is left for a test. Only one job can write an
    # entry at a place, so of two jobs that choose the same head one gets it, and the other looks again.
    def take(self) -> tuple[PullRequest, int, tuple[PullRequest, ...]] | None:
        while time.time() < self._last_start:
            snapshot = settle(self._hub, self._job)
            chosen = next(iter(snapshot.waiting()), None)

            if chosen is None:
                return None

            place = len(snapshot.log(chosen.head)) + 1

            if self._hub.append(chosen.head, place, Entry(Kind.TAKEN, *self._job, time.time())):
                self._hub.show(chosen.head, in_test(self._hub.run_url, self._job[0]))
                return chosen, place, snapshot.below.get(chosen.head, ())

        return None

    # Writes the result of the head after the entry at the place with which this job took it, and returns whether it
    # counts. It does not when another job took the head since, because this one was held for ended. A failed head below
    # goes before the head's own result.
    def report(self, head: str, place: int, result: Entry) -> bool:
        failed = self._hub.snapshot().failed_below(head)

        if failed is not None:
            result = contains_failed(failed, self._job, result)

        run, attempt = self._job
        counts = self._hub.append(head, place + 1, replace(result, run=run, attempt=attempt, written=time.time()))
        settle(self._hub, self._job)
        return counts
