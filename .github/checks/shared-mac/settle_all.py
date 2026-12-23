# Usage: python3 -B settle_all.py, on Linux in rerun-unstarted.yml, with GH_TOKEN, the variables of GitHub Actions,
# BASE, the branch whose pull requests share the Macs, and ACTION, what happened to the run that started the workflow.
# Brings the statuses and the requests for a Mac of all open pull requests in line and deletes the logs of the heads
# that no open pull request has. After the end of a run it also asks again for each Mac that is missing. At the start of
# a Tests run it does not, because mac-tests.yml asks for the Mac of that run at the same moment.
import os

import context
from settle import ask_again, settle

context.FOLDER.mkdir(exist_ok=True)
hub = context.hub(os.environ["GH_TOKEN"])
snapshot = settle(hub, context.job())

if os.environ["ACTION"] == "completed":
    ask_again(hub, snapshot)

hub.forget_all_but({pull_request.head for pull_request in snapshot.pull_requests})

for pull_request in snapshot.pull_requests:
    print(f"#{pull_request.number} at {pull_request.head}: {pull_request.shown}")
