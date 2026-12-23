# Usage: python3 -B report_head.py <address of the log>, in a job with a Mac after test_head.py, with GH_TOKEN, the
# variables of GitHub Actions and BASE in the environment.
# Writes the result in RESULT to the log and the status of the head in TASK. Without RESULT, the script of the test
# ended early, and the head counts as failed. Without an address, the result links to the run.
import os
import sys

import context
from entry import Entry
from kind import Kind
from mac_job import MacJob

task = context.read(context.TASK)
result = context.read(context.RESULT) if context.RESULT.exists() else {
    "kind": Kind.FAILED.value, "description": "Failed: the script that runs the tests on the Mac ended early"}
job = context.job()
hub = context.hub(os.environ["GH_TOKEN"])
entry = Entry(Kind(result["kind"]), *job, 0, result["description"], sys.argv[1] or f"{hub.run_url}/{job[0]}")

if MacJob(hub, job, context.last_start()).report(task["head"], task["place"], entry):
    print(f"#{task['number']} at {task['head']}: {entry.description}")
else:
    print(f"::warning::Another job took {task['head']} since. Its result counts, not this one: {entry.description}")
