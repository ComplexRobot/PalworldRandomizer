# Usage: python3 -B serve_mac.py, on Linux in serve-mac.yml, with GH_TOKEN, the variables of GitHub Actions, and MAC_RUN
# and MAC_ATTEMPT, the run of mac-tests.yml whose Mac it serves, in the environment.
# Hands that Mac one head after the other and writes each result. Runs no code of a pull request.
import os
import time

import context
from mac_job import MacJob

# GitHub ends the job of the Mac after 360 minutes. It may have started WAIT_MINUTES before this one, and the rest is
# for the cleaning and the uploads.
MAC_MINUTES = 350 - context.WAIT_MINUTES

# The minutes that the Mac may need for one head beyond the tests themselves.
SPARE_MINUTES = 15

job = int(os.environ["MAC_RUN"]), int(os.environ["MAC_ATTEMPT"])
hub = context.hub(served_run=job[0])
last_start = time.time() + (MAC_MINUTES - context.TEST_MINUTES) * 60

try:
    MacJob(hub, job, last_start, (context.TEST_MINUTES + SPARE_MINUTES) * 60).work()
finally:
    print(f"This job sent {hub.requests} requests to GitHub's REST API and {hub.queries} to its GraphQL API.")