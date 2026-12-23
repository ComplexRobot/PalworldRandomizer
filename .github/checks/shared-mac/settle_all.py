# Usage: python3 -B settle_all.py, on Linux in rerun-unstarted.yml, with GH_TOKEN and the variables of GitHub Actions in
# the environment.
# Brings the statuses and the requests for a Mac of all open pull requests in line, asks again for each Mac that is
# missing and deletes the logs that no open pull request and no job needs.
import context
from settle import ask_again, settle

hub = context.hub()
snapshot = settle(hub, context.job())
ask_again(hub, snapshot)
hub.forget_old_logs(snapshot)

for pull_request in snapshot.pull_requests:
    print(f"#{pull_request.number} at {pull_request.head}: {pull_request.shown}")