# Usage: python3 -B .github/checks/restart_jobs.py <run> <attempt>, in restart-jobs.yml, with GH_TOKEN and
# GITHUB_REPOSITORY in the environment. The attempt of the run has ended.
# Starts the jobs of the run again that ended without a result for a reason of their machine: a job that got no machine
# or lost it, and one that failed or hung before its first test. A job tells by its steps whether its tests had begun: a
# step whose name starts with PREPARATION comes before them, and so does GitHub's own FIRST_STEP. Any other step is a
# test, also one that compiles, because a change can break it.
# A job that got no machine starts again until GitHub refuses, which it does after 50 restarts of a run. For any other
# reason a job starts again up to MOST_RESTARTS times, because a change can cause these too, for example when it fills
# the memory of the machine. A job whose test failed stays as it is.
# Leaves the run alone when somebody or a newer push canceled it, when it has a newer attempt and when its branch is
# gone or has a newer commit. Waits while the workflow of the run is off, as during a landing, because GitHub restarts
# nothing then. Fails when that lasts longer than OFF_MINUTES or when a request fails again and again.
import enum
import itertools
import json
import os
import subprocess
import sys
import time
from typing import NamedTuple

from report import fail, print_warning

PREPARATION = "Prepare: "
FIRST_STEP = "Set up job"
MOST_RESTARTS = 2

# The conclusions of a job or a step that ended without success. A job that ran into its time limit is canceled too.
FAILURES = ("failure", "cancelled", "timed_out")

# What the annotations of a job say when somebody or a newer push canceled its run.
CANCELED = ("The run was canceled by", "Canceling since a higher priority waiting request")

# The seconds before a restart, in which a fault of GitHub or the network can end, those between two looks at a workflow
# that is off, and the minutes after which the wait for it ends.
PAUSE_SECONDS = 60
LOOK_SECONDS = 30
OFF_MINUTES = 60

# The seconds that a request may take, and those before each further try of one that failed.
REQUEST_SECONDS = 180
RETRY_SECONDS = (10, 60)


# Why a job starts again.
class Reason(enum.Enum):
    NO_MACHINE = "got no machine"
    LOST_MACHINE = "lost its machine"
    NO_TEST = "ended before its first test"


# What the annotations of a job say when GitHub gave it no machine or lost the machine.
MACHINE_REASONS = {"The job was not acquired by Runner": Reason.NO_MACHINE,
    "lost communication with the server": Reason.LOST_MACHINE,
    "The runner has received a shutdown signal": Reason.LOST_MACHINE}


# One run of a job: its name, its end, the ID of its copy in the newest attempt that lists it, whether that is the
# attempt that ended, whether it failed, its steps and the messages of its annotations.
class JobRun(NamedTuple):
    name: str
    ended: str
    job: int
    is_current: bool
    has_failed: bool
    steps: list[dict]
    messages: list[str]

    # Whether somebody or a newer push canceled the job.
    def is_canceled(self):
        return any(text in message for text in CANCELED for message in self.messages)

    # Why the job starts again, or None when it passed, a test of it failed or somebody canceled it.
    def reason(self):
        if not self.has_failed or self.is_canceled():
            return None

        reasons = (reason for text, reason in MACHINE_REASONS.items() if any(text in each for each in self.messages))
        return next(reasons, Reason.NO_TEST if ended_before_tests(self.steps) else None)


# Whether the first of the steps that failed is a preparation and no test came before it.
def ended_before_tests(steps):
    ordered = sorted(steps, key=lambda step: step["number"])
    before = [*itertools.takewhile(lambda step: step["conclusion"] not in FAILURES, ordered)]
    return len(before) < len(ordered) and all(step["name"] == FIRST_STEP or step["name"].startswith(PREPARATION)
        for step in ordered[:len(before) + 1])


# The runs of the jobs, from GitHub's list of the jobs of all attempts of a run and a function that gives the messages
# of a job by its ID. An attempt also lists each job that it did not run again, as a copy with a new ID, the old name
# and end and no annotations.
def job_runs(jobs, attempt, messages_of):
    copies = {}

    for job in sorted(jobs, key=lambda job: job["run_attempt"]):
        copies.setdefault((job["name"], job["completed_at"]), []).append(job)

    return [JobRun(name, ended, same[-1]["id"], same[-1]["run_attempt"] == attempt, same[-1]["conclusion"] in FAILURES,
        same[-1]["steps"], messages_of(same[0]["id"]) if same[-1]["conclusion"] in FAILURES else [])
        for (name, ended), same in copies.items()]


# The jobs of the attempt that start again, the one that ended first in front, by the runs of all its jobs. Without any
# when the run was canceled.
def restarts(runs):
    current = [run for run in runs if run.is_current]

    if any(run.is_canceled() for run in current):
        return []

    limited = [run.name for run in runs if run.reason() not in (None, Reason.NO_MACHINE)]
    return sorted((run for run in current if run.reason() is Reason.NO_MACHINE
        or run.reason() is not None and limited.count(run.name) <= MOST_RESTARTS), key=lambda run: run.ended)


# The request that starts the jobs again. GitHub refuses a second restart while the run goes on, so one request has to
# start them all. The one for all failed jobs would also restart those that must stay. Then only the first one starts,
# and the next one follows when the run ends again.
def request_for(run, chosen, runs):
    is_all = len(chosen) == sum(job.is_current and job.has_failed for job in runs)
    return f"actions/runs/{run}/rerun-failed-jobs" if is_all else f"actions/jobs/{chosen[0].job}/rerun"


# What GitHub's API answers to gh api with the arguments, for the path in the repo: one value for each line. Tries a
# request again that failed.
def github(path, *arguments):
    command = ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}", *arguments]

    for seconds in (*RETRY_SECONDS, None):
        try:
            answer = subprocess.run(command, capture_output=True, check=True, text=True, timeout=REQUEST_SECONDS)
            return [json.loads(line) for line in answer.stdout.splitlines()]
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as failure:
            problem = f"The request {path} failed: {failure.stderr or failure}"

            if seconds is None:
                fail(problem)

            print_warning(problem)
            time.sleep(seconds)


# The messages of the annotations of the job.
def messages(job):
    return github(f"check-runs/{job}/annotations", "--paginate", "--jq", ".[].message | tojson")


# Waits until the workflow is on. Fails when it stays off.
def wait_for_workflow(workflow):
    end = time.monotonic() + OFF_MINUTES * 60

    while github(f"actions/workflows/{workflow}", "--jq", ".state | tojson") != ["active"]:
        if time.monotonic() > end:
            fail(f"The workflow was off for {OFF_MINUTES} minutes, so GitHub restarts no job of it.")

        time.sleep(LOOK_SECONDS)


# Why the run must stay as it is, or None. The branch of a pull request that landed or was closed for good is gone.
def obstacle(run, attempt):
    newest, branch, commit = github(f"actions/runs/{run}", "--jq",
        "(.run_attempt, .head_branch, .head_sha) | tojson")
    heads = github(f"git/matching-refs/heads/{branch}", "--jq", ".[] | [.ref, .object.sha] | tojson")

    if newest != attempt:
        return f"The run is at attempt {newest}, past attempt {attempt}."

    return None if [f"refs/heads/{branch}", commit] in heads else f"{commit} is not the newest commit of {branch}."


# Starts the jobs of the run again that ended without a result, or says why not.
def main(run, attempt):
    workflow, conclusion = github(f"actions/runs/{run}", "--jq", "(.workflow_id, .conclusion) | tojson")

    if conclusion == "cancelled":
        print("The run was canceled. Nothing starts again.")
        return

    runs = job_runs(github(f"actions/runs/{run}/jobs?filter=all", "--paginate", "--jq", ".jobs[] | tojson"), attempt,
        messages)

    for job in runs:
        if job.is_current and job.has_failed:
            reason = job.reason()
            print(f"{job.name}: {reason.value if reason else 'a test failed, or somebody canceled it'}.")

    chosen = restarts(runs)

    if not chosen:
        print("Nothing starts again.")
        return

    time.sleep(PAUSE_SECONDS)
    wait_for_workflow(workflow)

    if problem := obstacle(run, attempt):
        print(f"{problem} Nothing starts again.")
        return

    request = request_for(run, chosen, runs)
    github(request, "--method", "POST", "--silent")
    print(f"Sent {request}. These jobs wait for a restart: {', '.join(job.name for job in chosen)}.")


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
