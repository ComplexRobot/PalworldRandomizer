# The Linux side of one job with a Mac: hands it one head after the other from the list that all such jobs share, and
# writes their results.
import subprocess
import time
from dataclasses import replace

from display import in_test
from entry import Entry
from kind import Kind
from settle import settle
from task import Task, end_of

# The seconds between two looks at GitHub during a test. A Mac cleans for about 25 s after a test and then waits for the
# next look, so a longer pause costs its time. One look takes one request and one point of the 1,000 of each that GitHub
# gives the tokens of all workflows of the repo per hour. With what each head takes besides, a Mac takes about 90
# requests in an hour.
LOOK_SECONDS = 90


# One job, named by its run and attempt.
class MacJob:
    # Works through the hub. No test starts after last_start, in seconds since 1970, and each has the most seconds.
    def __init__(self, hub, job: tuple[int, int], last_start: float, most_seconds: float) -> None:
        self._hub = hub
        self._job = job
        self._last_start = last_start
        self._most_seconds = most_seconds

    # Hands heads to the Mac until none waits, no time is left or the job of the Mac ended, and tells the Mac.
    def work(self) -> None:
        while (handed := self.take()) is not None:
            task, below = handed
            self.report(task, self.wait(task, below))

        self._hub.append(end_of(self._job), 1, Entry(Kind.ENDED, *self._job, time.time()))

    # Hands the first head that waits to the Mac, and returns the task with the numbers and heads of the pull requests
    # below. Only one job can write an entry at a place, so of two jobs that choose the same head one gets it, and the
    # other looks again.
    def take(self) -> tuple[Task, list[tuple[int, str]]] | None:
        while True:
            snapshot = settle(self._hub, self._job)
            chosen = next(iter(snapshot.waiting(self._job)), None)

            if chosen is None or self._job not in snapshot.live_jobs or time.time() > self._last_start:
                return None

            task = Task(chosen.head, len(snapshot.log(chosen.head)) + 1, Entry(Kind.TAKEN, *self._job, time.time(),
                number=chosen.number, base=chosen.base, tests_run=chosen.tests_run))

            if self._hub.append(task.head, task.place, task.entry):
                self._hub.show(task.head, in_test(self._hub.run_url, self._job[0]))
                print(f"The Mac gets #{chosen.number} at {task.head}, whose other tests are "
                    f"{chosen.tests.name.lower()}.", flush=True)
                return task, [(lower.number, lower.head) for lower in snapshot.below.get(task.head, ())]

    # Waits for the result of the task. Ends without one when the job of the Mac ended or has had the head for too long,
    # and when the result no longer matters. A look at GitHub that fails says nothing.
    def wait(self, task: Task, below: list[tuple[int, str]]) -> Entry:
        while time.time() < task.entry.written + self._most_seconds:
            time.sleep(LOOK_SECONDS)

            try:
                snapshot = self._hub.look(task, below)
                result = self._hub.result(task)
            except (subprocess.SubprocessError, OSError) as failure:
                print(f"::warning::The look at GitHub during the test failed: {failure}", flush=True)
                continue

            if result is not None:
                return result

            if not snapshot.is_in_test(task.head):
                break

            reason = snapshot.reason_to_stop(task.head)

            if reason is not None:
                return replace(task.entry, kind=Kind.FREED, description=f"Stopped: {reason}")

        return replace(task.entry, kind=Kind.FAULT, description="The Mac gave no result")

    # Writes the result after the entry that handed the head to the Mac. It does not count when the head was handed to
    # another job since.
    def report(self, task: Task, result: Entry) -> None:
        run, attempt = self._job
        entry = replace(result, run=run, attempt=attempt, written=time.time())
        counts = self._hub.append(task.head, task.place + 1, entry)
        print(f"#{task.entry.number} at {task.head}: {entry.kind.value}. {entry.description}"
            f"{'' if counts else '. Another job got the head since, so this does not count.'}", flush=True)