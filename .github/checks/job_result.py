# How a job of a workflow run ended, read from the lists of GitHub's API, and whether restart_jobs.py has a reason to
# start it again.
import itertools
import operator
from typing import NamedTuple

from restart_reason import RestartReason

# The start of the name of each step that only gets the machine ready, and GitHub's own step before all others.
PREPARATION = "Prepare: "
FIRST_STEP = "Set up job"

# The start of the name of each step that only uploads files. A step that tests must not have such a name.
UPLOAD = "Upload "

# The conclusions of a job or a step. That of a job is CANCELED_END also when it got no machine or ran into its time
# limit, and that of a step when it still ran at the end of its job, unless the machine was lost with it.
FAILED_END = "failure"
CANCELED_END = "cancelled"
SKIPPED_END = "skipped"
FAILURES = (FAILED_END, CANCELED_END, "timed_out")

# What the annotations of a job say when somebody or a newer push canceled its run, when GitHub gave it no machine and
# when GitHub lost the machine.
CANCELED_TEXTS = ("The run was canceled by", "Canceling since a higher priority waiting request")
NO_MACHINE_TEXT = "The job was not acquired by Runner"
LOST_MACHINE_TEXT = "lost communication with the server"


# A step of a job: its name and its conclusion, which is None when the machine was lost before the step ended.
class _Step(NamedTuple):
    name: str
    conclusion: str | None

    # Whether the step only gets the machine ready.
    def is_preparation(self):
        return self.name == FIRST_STEP or self.name.startswith(PREPARATION)


# The end of a job in one attempt of a run: the name of the job, the time, its ID in that attempt and in the newest
# attempt that lists it, whether that one is the attempt that ended, the conclusion and the steps in their order.
class JobResult(NamedTuple):
    name: str
    ended: str
    first_id: int
    newest_id: int
    is_current: bool
    conclusion: str
    steps: tuple[_Step, ...]

    # Whether the job ended without success.
    def has_failed(self):
        return self.conclusion in FAILURES

    # Why the job starts again, by the messages of its annotations, or None when it stays as it is.
    def restart_reason(self, messages):
        if not self.has_failed() or self.conclusion == CANCELED_END and tells_cancel(messages):
            return None

        if any(NO_MACHINE_TEXT in message for message in messages):
            return RestartReason.NO_MACHINE

        if self._ended_before_tests():
            return RestartReason.NO_TEST

        if self._lost_machine(messages) and not self._has_failed_test():
            return RestartReason.LOST_MACHINE
        return RestartReason.NO_UPLOAD if self._has_failed_only_at_uploads() else None

    # Whether the first step that failed is a preparation and no test came before it.
    def _ended_before_tests(self):
        before = [*itertools.takewhile(lambda step: step.conclusion not in FAILURES, self.steps)]
        return len(before) < len(self.steps) and all(step.is_preparation() for step in self.steps[:len(before) + 1])

    # Whether a step failed and each one that did only uploads files.
    def _has_failed_only_at_uploads(self):
        failed = [step for step in self.steps if step.conclusion in FAILURES]
        return bool(failed) and all(step.name.startswith(UPLOAD) for step in failed)

    # Whether the job lost its machine. Of a machine that died, GitHub can say only that the job ran into its time
    # limit, and then it lists no step. When a machine shuts down, its runner cancels the step that runs, and the job
    # ends as failed. At a time limit and in a canceled run, the job itself ends as canceled.
    def _lost_machine(self, messages):
        was_shut_down = self.conclusion == FAILED_END and any(step.conclusion == CANCELED_END for step in self.steps)
        return not self.steps or was_shut_down or any(LOST_MACHINE_TEXT in message for message in messages)

    # Whether a test failed while the machine still worked, which a step shows that ran after it.
    def _has_failed_test(self):
        after = itertools.dropwhile(lambda step: step.is_preparation() or step.conclusion != FAILED_END, self.steps)
        return any(step.conclusion != SKIPPED_END for step in itertools.islice(after, 1, None))


# Whether the messages of a job with the conclusion CANCELED_END tell that somebody or a newer push canceled its run.
# GitHub says nothing about a job that still waited for others.
def tells_cancel(messages):
    return not messages or any(text in message for text in CANCELED_TEXTS for message in messages)


# The results of the jobs, from GitHub's lists of the jobs of all attempts up to this one. An attempt also lists each
# job that it did not run again, as a copy with a new ID, the old name and end and no annotations.
def job_results(jobs, attempt):
    same_result = operator.itemgetter("name", "completed_at")
    ordered = sorted(jobs, key=lambda job: (*same_result(job), job["run_attempt"]))
    return [_job_result([*copies], attempt) for _, copies in itertools.groupby(ordered, same_result)]


# The result that all copies of a job give, the oldest copy first.
def _job_result(copies, attempt):
    newest = copies[-1]
    steps = sorted(newest["steps"], key=operator.itemgetter("number"))
    return JobResult(newest["name"], newest["completed_at"], copies[0]["id"], newest["id"],
        newest["run_attempt"] == attempt, newest["conclusion"],
        tuple(_Step(step["name"], step["conclusion"]) for step in steps))
