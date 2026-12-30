# Usage: python -B .github/checks/restart_jobs_cases.py, with PyYAML from PyPI on the PYTHONPATH.
# The cases of restart_jobs.py: which jobs of a run start again, by the lists of jobs that GitHub gives, which request
# the script sends, when it sends none, and which annotations it reads. No case asks GitHub. The last case checks the
# steps and the time limits in TESTS_WORKFLOW.
import contextlib
import io
import unittest
from unittest import mock

import restart_jobs
from fake_attempts import FakeAttempts
from job_result import CANCELED_END, FAILED_END, FIRST_STEP, PREPARATION, SKIPPED_END
from macos_jobs import TESTS_WORKFLOW, WORKFLOWS, jobs_of
from restart_jobs import MOST_RESTARTS, is_run_canceled, main, request_for, restarts

PASSED_END = "success"

NO_MACHINE = "The job was not acquired by Runner of type hosted even after multiple attempts"
LOST = "The hosted runner lost communication with the server. Anything in your workflow that terminates the runner"
CANCELED = "The run was canceled by @somebody."
REPLACED = "Canceling since a higher priority waiting request for tests-1 exists"
LIMIT = "The job has exceeded the maximum execution time of 45m0s"
INTERRUPTED = "The operation was canceled."

# The steps of a job, each its name and its conclusion.
READY = ((FIRST_STEP, PASSED_END), (f"{PREPARATION}check out the change", PASSED_END))
LAST = ("Complete job", PASSED_END)
NOT_READY = (*READY, (f"{PREPARATION}install the packages", FAILED_END), ("Tests", SKIPPED_END), LAST)
TEST_FAILED = (*READY, ("Tests", FAILED_END), LAST)
TEST_HUNG = (*READY, ("Tests", CANCELED_END), LAST)

# A job that starts again.
STOPPED_JOB = ("Job", FAILED_END, NOT_READY)

WORKFLOW_ID = 7
RUN_ID = 5
COMMIT = "0123abc"


# The reasons of the failed jobs at the end of the last attempt.
def reasons_of(attempts):
    return {result: result.restart_reason(attempts.messages_of(result.first_id)) for result in attempts.results()
        if result.has_failed()}


# The names of the jobs that start again after the last attempt when nobody canceled it.
def restarted(attempts):
    return [result.name for result in restarts(reasons_of(attempts))]


# The paths to which the script posts after the first attempt of a run with the jobs, and the IDs of the jobs whose
# annotations it reads. GitHub answers with the conclusion of the run, its newest attempt, the newest commit of its
# branch and one state of its workflow after the other.
def posted_and_read(jobs=(STOPPED_JOB,), conclusion=FAILED_END, newest=1, commit=COMMIT, states=("active",)):
    attempts = FakeAttempts().add(*jobs)
    posted = []
    read = []
    left = [*states]

    # Answers as GitHub does.
    def answer(path, *arguments):
        if "POST" in arguments:
            posted.append(path)
            return []

        if path.startswith("check-runs/"):
            read.append(int(path.split("/")[1]))
            return attempts.messages_of(read[-1])

        if path == f"actions/workflows/{WORKFLOW_ID}":
            return [left.pop(0) if len(left) > 1 else left[0]]

        heads = [["refs/heads/agent/change", commit], ["refs/heads/agent/change-2", COMMIT]]
        return {f"actions/runs/{RUN_ID}/attempts/1": [WORKFLOW_ID, conclusion],
            f"actions/runs/{RUN_ID}/attempts/1/jobs": attempts.jobs_of(1),
            f"actions/runs/{RUN_ID}": [newest, "agent/change", COMMIT],
            "git/matching-refs/heads/agent/change": heads}[path]

    with (mock.patch.object(restart_jobs, "github", answer), mock.patch.object(restart_jobs.time, "sleep"),
        contextlib.redirect_stdout(io.StringIO())):
        main(RUN_ID, 1)

    return posted, read


# The cases of restart_jobs.py.
class RestartCases(unittest.TestCase):
    # Runs the job beside one that passed. When starts is true, fails unless the job alone starts again. Otherwise fails
    # when any job does.
    def check(self, job, starts):
        with self.subTest(job=job):
            attempts = FakeAttempts().add(("Passed", PASSED_END, READY), ("Job", *job))
            self.assertEqual(["Job"] if starts else [], restarted(attempts))

    # The job got no machine, failed or hung before its first test, or lost its machine. A machine that died leaves no
    # step and only the message about the time limit. One that shut down leaves a canceled step in a failed job.
    def test_a_job_without_a_result_starts_again(self):
        for job in ((CANCELED_END, (), NO_MACHINE), (FAILED_END, NOT_READY), (FAILED_END, ((FIRST_STEP, FAILED_END),)),
            (CANCELED_END, (*READY, (f"{PREPARATION}download the app", CANCELED_END)), LIMIT),
            (CANCELED_END, (), LIMIT), (FAILED_END, TEST_HUNG, INTERRUPTED),
            (FAILED_END, (*READY, ("Tests", None)), LOST),
            (FAILED_END, (*READY, ("Tests", FAILED_END), ("Later tests", SKIPPED_END)), LOST)):
            self.check(job, True)

    # A test failed or ran into the time limit, also before a later preparation failed.
    def test_a_job_whose_tests_have_a_result_stays(self):
        for job in ((FAILED_END, TEST_FAILED), (CANCELED_END, TEST_HUNG, LIMIT, INTERRUPTED),
            (FAILED_END, (*READY, ("Tests", PASSED_END), (f"{PREPARATION}install the packages", FAILED_END))),
            (FAILED_END, (*READY, ("Tests", FAILED_END), (f"{PREPARATION}install the packages", FAILED_END)))):
            self.check(job, False)

    # A test failed, and another step still ran before the job lost its machine or while it did.
    def test_a_failed_test_counts_when_the_machine_is_lost_later(self):
        for job in ((FAILED_END, TEST_FAILED, LOST),
            (FAILED_END, (*READY, ("Tests", FAILED_END), ("Later tests", None)), LOST),
            (FAILED_END, (*READY, ("Tests", FAILED_END), ("Later tests", CANCELED_END), LAST), INTERRUPTED)):
            self.check(job, False)

    # A job that fails before its tests each time starts again MOST_RESTARTS times.
    def test_the_restarts_of_a_job_that_had_a_machine_are_limited(self):
        attempts = FakeAttempts().add(STOPPED_JOB)

        for _ in range(MOST_RESTARTS):
            self.assertEqual(["Job"], restarted(attempts))
            attempts.add(STOPPED_JOB)

        self.assertEqual([], restarted(attempts))

    # Attempts without a machine count for no limit, and the copies of a job that did not run again do not either.
    def test_missing_machines_and_copies_use_up_no_restart(self):
        other = ("Other", CANCELED_END, (), NO_MACHINE)
        attempts = FakeAttempts().add(STOPPED_JOB, other)

        for _ in range(MOST_RESTARTS + 3):
            attempts.add(other)
            self.assertEqual(["Job", "Other"], sorted(restarted(attempts)))

    # A copy has no annotations, so the reason comes from the job itself.
    def test_a_copy_keeps_the_reason_of_its_job(self):
        attempts = FakeAttempts().add(*((name, CANCELED_END, (), NO_MACHINE) for name in ("First", "Second")))
        attempts.add(("First", PASSED_END, READY))
        self.assertEqual(["Second"], restarted(attempts))

    # One request restarts all failed jobs, unless one of them must stay. Then it restarts one job, by its newest ID.
    def test_a_job_whose_test_failed_is_not_in_the_request(self):
        stopped = ("Two", FAILED_END, NOT_READY)
        reasons = reasons_of(FakeAttempts().add(("One", FAILED_END, NOT_READY), stopped))
        self.assertEqual(f"actions/runs/{RUN_ID}/rerun-failed-jobs", request_for(RUN_ID, restarts(reasons), reasons))
        attempts = FakeAttempts().add(("One", FAILED_END, TEST_FAILED), stopped, ("Three", FAILED_END, NOT_READY))
        reasons = reasons_of(attempts.add(("Three", PASSED_END, READY)))
        self.assertEqual("actions/jobs/5/rerun", request_for(RUN_ID, restarts(reasons), reasons))

    # Somebody or a newer push canceled the run. Nothing starts again, not even a job that had failed before, and the
    # script reads the annotations of one canceled job. GitHub gives no message when that job still waited for another.
    def test_a_canceled_run_stays_canceled(self):
        for messages in ((CANCELED, INTERRUPTED), (REPLACED,), ()):
            with self.subTest(messages=messages):
                canceled = [(name, CANCELED_END, TEST_HUNG, *messages) for name in ("Second", "Third")]
                self.assertEqual(([], [2]), posted_and_read((STOPPED_JOB, *canceled), CANCELED_END))

    # Somebody canceled the run while only a job ran that goes on after that.
    def test_a_canceled_run_without_a_canceled_job_stays_canceled(self):
        jobs = (STOPPED_JOB, ("Passed", PASSED_END, READY))
        self.assertEqual(([], []), posted_and_read(jobs, CANCELED_END))

    # The tests of one job hang until its time limit, for which GitHub can call the whole run canceled. The other job
    # still starts again. In the next attempt, the first job is a copy without annotations.
    def test_a_time_limit_cancels_no_run(self):
        hung = ("Hung", CANCELED_END, TEST_HUNG, LIMIT, INTERRUPTED)
        self.assertEqual(["actions/jobs/2/rerun"], posted_and_read((hung, STOPPED_JOB), CANCELED_END)[0])
        attempts = FakeAttempts().add(hung, STOPPED_JOB).add(STOPPED_JOB)
        self.assertFalse(is_run_canceled(CANCELED_END, attempts.results(), attempts.messages_of))

    # The script sends the request, also after a landing during which the workflow was off.
    def test_the_job_starts_again(self):
        for states in (("active",), ("disabled_manually", "disabled_manually", "active")):
            with self.subTest(states=states):
                self.assertEqual([f"actions/runs/{RUN_ID}/rerun-failed-jobs"], posted_and_read(states=states)[0])

    # The run has a newer attempt, or its branch a newer commit. The script reads no annotation.
    def test_an_outdated_run_stays_as_it_is(self):
        for change in ({"newest": 2}, {"commit": "newer"}):
            with self.subTest(change=change):
                self.assertEqual(([], []), posted_and_read(**change))

    # Somebody restarts the run or pushes while the script waits.
    def test_a_run_that_gets_outdated_stays_as_it_is(self):
        with mock.patch.object(restart_jobs, "is_outdated", side_effect=(False, True)):
            self.assertEqual([], posted_and_read()[0])

    # A test failed, so the script sends no request.
    def test_a_failed_test_sends_no_request(self):
        self.assertEqual([], posted_and_read((("Job", FAILED_END, TEST_FAILED),))[0])

    # The workflow stays off. The script fails, and its run says so.
    def test_a_workflow_that_stays_off_is_an_error(self):
        with mock.patch.object(restart_jobs, "OFF_MINUTES", -1), self.assertRaises(SystemExit):
            posted_and_read(states=("disabled_manually",))

    # Each preparation has a time limit, so that a download that hangs ends, and comes before the first test of its job.
    # Each job has one too, so that GitHub notices a machine that died.
    def test_each_preparation_has_a_limit_and_comes_before_the_tests(self):
        for name, job in jobs_of(WORKFLOWS / TESTS_WORKFLOW).items():
            are_preparations = [step.get("name", "").startswith(PREPARATION) for step in job["steps"]]
            have_limits = ["timeout-minutes" in step for step in job["steps"]]

            with self.subTest(job=name):
                self.assertIn("timeout-minutes", job)
                count = sum(are_preparations)
                self.assertGreater(count, 0)
                self.assertEqual([True] * count, are_preparations[:count])
                self.assertEqual([True] * count, have_limits[:count])


if __name__ == "__main__":
    unittest.main()
