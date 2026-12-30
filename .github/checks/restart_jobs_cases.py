# Usage: python -B .github/checks/restart_jobs_cases.py, with PyYAML from PyPI on the PYTHONPATH.
# The cases of restart_jobs.py: which jobs of a run start again, by the lists of jobs that GitHub gives, and when the
# script sends no request. No case asks GitHub. The last one checks the steps and the time limits in tests.yml.
import contextlib
import io
import unittest
from unittest import mock

import yaml

import restart_jobs
from restart_jobs import FIRST_STEP, MOST_RESTARTS, PREPARATION, job_runs, main, request_for, restarts
from text_files import ENCODING

NO_MACHINE = "The job was not acquired by Runner of type hosted even after multiple attempts"
LOST = "The hosted runner lost communication with the server. Anything in your workflow that terminates the runner"
CANCELED = "The run was canceled by @somebody."
REPLACED = "Canceling since a higher priority waiting request for tests-1 exists"
LIMIT = "The job has exceeded the maximum execution time of 45m0s"

# The steps of a job, each its name and its end.
READY = [(FIRST_STEP, "success"), (f"{PREPARATION}check out the change", "success")]
NOT_READY = [*READY, (f"{PREPARATION}install the packages", "failure"), ("Tests", "skipped"),
    ("Complete job", "success")]
TEST_FAILED = [*READY, ("Tests", "failure"), ("Complete job", "success")]

WORKFLOW = 7
RUN = 5
COMMIT = "0123abc"


# The jobs of a run with several attempts, as GitHub lists them, and the messages of their annotations.
class Attempts:
    # Starts without a job.
    def __init__(self):
        self.jobs = []
        self.messages = {}

    # Adds an attempt with the jobs that ran in it, each its name, end, steps and message. It also lists the others of
    # the attempt before it, as copies without annotations.
    def add(self, *ran):
        number = self.count() + 1
        names = [name for name, *_ in ran]
        copies = [job for job in self.jobs if job["run_attempt"] == number - 1 and job["name"] not in names]
        self.jobs += [{**job, "id": len(self.jobs) + place, "run_attempt": number}
            for place, job in enumerate(copies, start=1)]

        for name, conclusion, steps, *message in ran:
            job = len(self.jobs) + 1
            listed = [{"number": place, "name": step, "conclusion": end} for place, (step, end) in enumerate(steps)]
            self.jobs.append({"id": job, "name": name, "conclusion": conclusion, "steps": listed, "run_attempt": number,
                "completed_at": f"attempt {number}"})
            self.messages[job] = message

        return self

    # The number of attempts.
    def count(self):
        return max((job["run_attempt"] for job in self.jobs), default=0)

    # The runs of all jobs at the end of the last attempt.
    def runs(self):
        return job_runs(self.jobs, self.count(), lambda job: self.messages.get(job, []))

    # The names of the jobs that start again after an attempt with this conclusion.
    def restarted(self, conclusion="failure"):
        return [run.name for run in restarts(self.runs(), conclusion)]


# Which jobs of a run start again.
class RestartCases(unittest.TestCase):
    # Each reason of the machine starts the job again, beside one that passed.
    def test_a_job_without_a_result_starts_again(self):
        for job in (("cancelled", [], NO_MACHINE), ("failure", TEST_FAILED, LOST), ("cancelled", [], LIMIT),
            ("failure", NOT_READY),
            ("cancelled", [*READY, (f"{PREPARATION}download the app", "cancelled")], LIMIT),
            ("failure", [(FIRST_STEP, "failure")])):
            with self.subTest(job=job):
                run = Attempts().add(("Passed", "success", READY), ("Job", *job))
                self.assertEqual(["Job"], run.restarted())

    # A job whose test failed or ran into the time limit stays, also when a later preparation failed too.
    def test_a_job_whose_tests_began_stays(self):
        for job in (("failure", TEST_FAILED), ("cancelled", [*READY, ("Tests", "cancelled")], LIMIT),
            ("failure", [*READY, ("Tests", "success"), (f"{PREPARATION}install the packages", "failure")]),
            ("failure", [*READY, ("Tests", "failure"), (f"{PREPARATION}install the packages", "failure")])):
            with self.subTest(job=job):
                self.assertEqual([], Attempts().add(("Job", *job)).restarted())

    # Somebody or a newer push canceled the run. Nothing starts again, not even a job that had failed before. GitHub
    # gives no message when the other job still waited for one that it needs.
    def test_a_canceled_run_stays_canceled(self):
        for messages in ([CANCELED], [REPLACED], []):
            with self.subTest(messages=messages):
                run = Attempts().add(("Failed", "failure", NOT_READY), ("Canceled", "cancelled", [], *messages))
                self.assertEqual([], run.restarted("cancelled"))

    # Somebody canceled the run while only a job ran that goes on after that.
    def test_a_canceled_run_without_a_canceled_job_stays_canceled(self):
        run = Attempts().add(("Failed", "failure", NOT_READY), ("Passed", "success", READY))
        self.assertEqual([], run.restarted("cancelled"))

    # The tests of one job hang until its time limit, for which GitHub can call the whole run canceled. The other job
    # still starts again.
    def test_a_time_limit_cancels_no_run(self):
        run = Attempts().add(("Hung", "cancelled", [*READY, ("Tests", "cancelled")], LIMIT),
            ("Job", "failure", NOT_READY))
        self.assertEqual(["Job"], run.restarted("cancelled"))

    # A job that fails before its tests each time starts again MOST_RESTARTS times.
    def test_the_restarts_of_a_job_that_had_a_machine_are_limited(self):
        run = Attempts().add(("Job", "failure", NOT_READY))

        for _ in range(MOST_RESTARTS):
            self.assertEqual(["Job"], run.restarted())
            run.add(("Job", "failure", NOT_READY))

        self.assertEqual([], run.restarted())

    # Attempts without a machine count for no limit, and the copies of a job that did not run again do not either.
    def test_missing_machines_and_copies_use_up_no_restart(self):
        run = Attempts().add(("Job", "failure", NOT_READY), ("Other", "cancelled", [], NO_MACHINE))

        for _ in range(MOST_RESTARTS + 3):
            run.add(("Other", "cancelled", [], NO_MACHINE))
            self.assertEqual(["Job", "Other"], sorted(run.restarted()))

    # A copy has no annotations, so the reason comes from the job itself.
    def test_a_copy_keeps_the_reason_of_its_job(self):
        run = Attempts().add(("First", "cancelled", [], NO_MACHINE), ("Second", "cancelled", [], NO_MACHINE))
        run.add(("First", "success", READY))
        self.assertEqual(["Second"], run.restarted())

    # One request restarts all failed jobs, unless one of them must stay. Then it restarts one job.
    def test_a_job_whose_test_failed_is_not_in_the_request(self):
        run = Attempts().add(("One", "failure", NOT_READY), ("Two", "failure", NOT_READY)).runs()
        self.assertEqual("actions/runs/5/rerun-failed-jobs", request_for(RUN, restarts(run, "failure"), run))
        run = Attempts().add(("Red", "failure", TEST_FAILED), ("Two", "failure", NOT_READY)).runs()
        self.assertEqual("actions/jobs/2/rerun", request_for(RUN, restarts(run, "failure"), run))


# When the script sends the request.
class RequestCases(unittest.TestCase):
    # Runs the script on the first attempt of a run with the job, while GitHub answers with the fields in the place of
    # the usual ones. Returns the paths that the script posted to.
    def posted(self, job=("Job", "failure", NOT_READY), newest=1, commit=COMMIT, states=("active",)):
        run = Attempts().add(job)
        posted = []
        left = [*states]

        # Answers as GitHub does.
        def answer(path, *arguments):
            if "POST" in arguments:
                posted.append(path)
                return []

            if path.startswith("check-runs/"):
                return run.messages[int(path.split("/")[1])]

            if path == f"actions/workflows/{WORKFLOW}":
                return [left.pop(0) if len(left) > 1 else left[0]]

            heads = [["refs/heads/agent/change", commit], ["refs/heads/agent/change-2", COMMIT]]
            return {f"actions/runs/{RUN}/attempts/1": [WORKFLOW, "failure"],
                f"actions/runs/{RUN}/attempts/1/jobs": run.jobs,
                f"actions/runs/{RUN}": [newest, "agent/change", COMMIT],
                "git/matching-refs/heads/agent/change": heads}[path]

        with (mock.patch.object(restart_jobs, "github", answer), mock.patch.object(restart_jobs.time, "sleep"),
            contextlib.redirect_stdout(io.StringIO())):
            main(RUN, 1)

        return posted

    # The job starts again, also after a landing during which the workflow was off.
    def test_the_job_starts_again(self):
        for states in (("active",), ("disabled_manually", "disabled_manually", "active")):
            with self.subTest(states=states):
                self.assertEqual([f"actions/runs/{RUN}/rerun-failed-jobs"], self.posted(states=states))

    # The run was canceled, somebody restarted it already, or the branch has a newer commit.
    def test_a_run_that_is_over_stays_as_it_is(self):
        for change in ({"job": ("Job", "cancelled", [], CANCELED)}, {"newest": 2}, {"commit": "newer"},
            {"job": ("Job", "failure", TEST_FAILED)}):
            with self.subTest(change=change):
                self.assertEqual([], self.posted(**change))

    # The workflow stays off. The script fails, and its run says so.
    def test_a_workflow_that_stays_off_is_an_error(self):
        with mock.patch.object(restart_jobs, "OFF_MINUTES", -1), self.assertRaises(SystemExit):
            self.posted(states=("disabled_manually",))


# The jobs of tests.yml.
class StepCases(unittest.TestCase):
    # Each preparation has a time limit, so that a download that hangs ends, and comes before the first test of its job.
    # Each job has one too, so that GitHub notices a machine that died.
    def test_each_preparation_has_a_limit_and_comes_before_the_tests(self):
        with open(".github/workflows/tests.yml", encoding=ENCODING) as file:
            jobs = yaml.safe_load(file)["jobs"]

        for job, content in jobs.items():
            are_preparations = [step.get("name", "").startswith(PREPARATION) for step in content["steps"]]
            limits = ["timeout-minutes" in step for step in content["steps"]]

            with self.subTest(job=job):
                self.assertIn("timeout-minutes", content)
                count = sum(are_preparations)
                self.assertGreater(count, 0)
                self.assertEqual([True] * count, are_preparations[:count])
                self.assertEqual([True] * count, limits[:count])


if __name__ == "__main__":
    unittest.main()
