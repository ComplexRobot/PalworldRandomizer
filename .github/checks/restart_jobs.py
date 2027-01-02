# Usage: python3 -B .github/checks/restart_jobs.py <run> <attempt>, in restart-jobs.yml, with GH_TOKEN and
# GITHUB_REPOSITORY in the environment. The attempt of the run has ended.
# Starts the jobs of the run again that ended without a result because of their machine: a job that got no machine, one
# that lost it, also in the middle of its tests, and one that failed or hung before its first test. Also starts a job
# again in which nothing but uploads failed. A job tells by its steps whether its tests had begun: a step whose name
# starts with PREPARATION comes before them, and so does GitHub's own FIRST_STEP. A step whose name starts with UPLOAD
# tests nothing. Any other step is a test, also one that compiles, because a change can break it.
# A job stays as it is when a test failed while the machine still worked, also when the machine was lost after that. In
# four rare cases a job starts again although a test of it failed:
# - The machine died later. GitHub then lists no step of the job.
# - The machine was lost before a step ran after the failed test. Only such a step shows that the machine still worked.
# - The machine shut down during the step in which the test failed, because that step goes on after a failed test.
#   GitHub then shows the step as canceled.
# - The job depends on a job that starts again. GitHub then restarts both.
# A job that got no machine starts again until GitHub refuses, which it does after 50 restarts of a run. For any other
# reason a job starts again up to MOST_RESTARTS times, because a change can cause these too, for example when it fills
# the memory of the machine or builds no file to upload.
# Leaves the run alone when somebody or a newer push canceled it, when it has a newer attempt and when its branch is
# gone or has a newer commit. Waits while the workflow of the run is off, as during a landing, because GitHub restarts
# nothing then. Fails when that lasts longer than OFF_MINUTES or when a request fails again and again.
import json
import os
import subprocess
import sys
import time

from job_result import CANCELED_END, job_results, tells_cancel
from report import fail, print_warning
from restart_reason import RestartReason

MOST_RESTARTS = 2

# The seconds before a restart, in which a fault of GitHub or the network can end, those between two looks at a workflow
# that is off, and the minutes after which the wait for it ends.
PAUSE_SECONDS = 60
LOOK_SECONDS = 30
OFF_MINUTES = 60

# The seconds that a request may take, and those before each further try of one that failed.
REQUEST_SECONDS = 180
RETRY_SECONDS = (10, 60)

NOTHING = "Nothing starts again."


# A request that failed at each try, with what went wrong at the last one.
class RequestError(Exception):
    pass


# Whether somebody or a newer push canceled the attempt with this conclusion and these results. GitHub also calls an
# attempt canceled in which one job got no machine or ran into its time limit, and only the messages of its canceled
# jobs tell that apart. Reads them job by job, until those of one tell of a cancel.
def is_run_canceled(conclusion, results, messages_of):
    canceled = [result for result in results if result.is_current and result.conclusion == CANCELED_END]
    return conclusion == CANCELED_END and (not canceled
        or any(tells_cancel(messages_of(result.first_id)) for result in canceled))


# The reasons for which the failed ones of the results start again, each None when its job stays as it is. messages_of
# gives the messages of the annotations of the job with an ID.
def reasons_of(results, messages_of):
    return {result: result.restart_reason(messages_of(result.first_id)) for result in results if result.has_failed()}


# The results of the jobs that start again, the one that ended first in front, by the reasons of all failed results.
def restarts(reasons):
    limited = [result.name for result, reason in reasons.items() if reason not in (None, RestartReason.NO_MACHINE)]
    return sorted((result for result, reason in reasons.items() if result.is_current and reason is not None
        and limited.count(result.name) <= MOST_RESTARTS), key=lambda result: result.ended)


# The request that starts the chosen jobs again. GitHub refuses a second restart while the run goes on, so one request
# has to start them all. The one for all failed jobs would also restart those that must stay. Then only the first one
# starts, and the next one follows when the run ends again.
def request_for(run_id, chosen, reasons):
    is_all = len(chosen) == sum(result.is_current for result in reasons)
    return f"actions/runs/{run_id}/rerun-failed-jobs" if is_all else f"actions/jobs/{chosen[0].newest_id}/rerun"


# What GitHub's API answers to gh api with the arguments, for the path in the repo: one value for each line. Tries a
# request again that failed, and raises RequestError after the last try.
def github(path, *arguments):
    command = ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}", *arguments]

    for seconds in (*RETRY_SECONDS, None):
        try:
            answer = subprocess.run(command, capture_output=True, check=True, text=True, timeout=REQUEST_SECONDS)
            return [json.loads(line) for line in answer.stdout.splitlines()]
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as failure:
            problem = f"The request {path} failed: {failure.stderr or failure}"

            if seconds is None:
                raise RequestError(problem) from failure

            print_warning(problem)
            time.sleep(seconds)


# The messages of the annotations of the job with the ID.
def annotation_messages(job_id):
    return github(f"check-runs/{job_id}/annotations", "--paginate", "--jq", ".[].message | tojson")


# The jobs that GitHub lists for each attempt of the run up to this one. GitHub fails at a request for those of all
# attempts at once when a run has many.
def listed_jobs(run_id, attempt):
    return [job for number in range(1, attempt + 1) for job in github(
        f"actions/runs/{run_id}/attempts/{number}/jobs", "--paginate", "--jq", ".jobs[] | tojson")]


# Waits until the workflow is on. Fails when it stays off.
def wait_for_workflow(workflow_id):
    end = time.monotonic() + OFF_MINUTES * 60

    while github(f"actions/workflows/{workflow_id}", "--jq", ".state | tojson") != ["active"]:
        if time.monotonic() > end:
            fail(f"The workflow was off for {OFF_MINUTES} minutes, so GitHub restarts no job of it.")

        time.sleep(LOOK_SECONDS)


# Whether the run has a newer attempt or its branch a newer commit, and then says so. The branch of a pull request that
# landed or was closed for good is gone, which counts too.
def is_outdated(run_id, attempt):
    newest, branch, commit = github(f"actions/runs/{run_id}", "--jq",
        "(.run_attempt, .head_branch, .head_sha) | tojson")
    heads = github(f"git/matching-refs/heads/{branch}", "--jq", ".[] | [.ref, .object.sha] | tojson")

    if newest != attempt:
        print(f"The run is at attempt {newest}, past attempt {attempt}.", NOTHING)
        return True

    if [f"refs/heads/{branch}", commit] not in heads:
        print(f"{commit} is not the newest commit of {branch}.", NOTHING)
        return True

    return False


# Sends the request that starts jobs of the run again, and returns whether GitHub said that it took it. GitHub can take
# it at a try whose answer gets lost, or somebody can restart the run during the tries. GitHub refuses the further tries
# then, because the run goes on. The run has a newer attempt in both cases, and nothing went wrong.
def send(request, run_id, attempt):
    try:
        github(request, "--method", "POST", "--silent")
        return True
    except RequestError as failure:
        # The look at the run can fail too, and would then be the only error that the log names.
        print(failure)

        if github(f"actions/runs/{run_id}", "--jq", ".run_attempt") == [attempt]:
            raise

        print("The run already has a newer attempt.")
        return False


# Starts the jobs again that have a reason for it, or says why none does. Reads no annotation of an outdated run.
def main(run_id, attempt):
    if is_outdated(run_id, attempt):
        return

    workflow_id, conclusion = github(f"actions/runs/{run_id}/attempts/{attempt}", "--jq",
        "(.workflow_id, .conclusion) | tojson")
    results = job_results(listed_jobs(run_id, attempt), attempt)

    if is_run_canceled(conclusion, results, annotation_messages):
        print("The run was canceled.", NOTHING)
        return

    reasons = reasons_of(results, annotation_messages)

    for result, reason in reasons.items():
        if result.is_current:
            print(f"{result.name}: {reason.value if reason else 'stays as it is'}.")

    chosen = restarts(reasons)

    if not chosen:
        print(NOTHING)
        return

    time.sleep(PAUSE_SECONDS)
    wait_for_workflow(workflow_id)

    if is_outdated(run_id, attempt):
        return

    request = request_for(run_id, chosen, reasons)

    if send(request, run_id, attempt):
        print(f"Sent {request}. These jobs wait for a restart: {', '.join(result.name for result in chosen)}.")


if __name__ == "__main__":
    try:
        main(*map(int, sys.argv[1:]))
    except RequestError as failure:
        fail(failure)
