# Usage: python3 -B settle_all.py, on Linux in rerun-unstarted.yml, with GH_TOKEN and the variables of GitHub Actions in
# the environment.
# Brings the statuses and the requests for a Mac of all open pull requests in line, asks again for each Mac that is
# missing and deletes the logs that no open pull request and no job needs.
import os

import context
from settle import ask_again, settle

# The pages of 100 runs that the schedule reads, for the pull requests that waited for days. The 100 newest are those of
# half a day.
SCHEDULED_PAGES = 10

hub = context.hub(pages=SCHEDULED_PAGES if os.environ["GITHUB_EVENT_NAME"] == "schedule" else 1)
snapshot = settle(hub, context.job())
ask_again(hub, snapshot)
hub.forget_old_logs(snapshot)

for pull_request in snapshot.pull_requests:
    print(f"#{pull_request.number} at {pull_request.head}: {pull_request.shown}")