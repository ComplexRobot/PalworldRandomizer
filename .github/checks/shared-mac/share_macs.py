# Usage: python3 -B share_macs.py, on Linux in share-macs.yml, with GH_TOKEN and the variables of GitHub Actions in the
# environment.
# Coordinates the Macs until nothing is left to do, or starts the next run when its time is over before that. Fails when
# GitHub refuses that start. Runs no code of a pull request.
import os
import time

from coordinator import Coordinator
from github_hub import GitHubHub
from history import History
from merges import Merges

# GitHub ends the job after 360 minutes.
WORK_MINUTES = 340


# Coordinates the Macs of the repo.
def main() -> None:
    repository = os.environ["GITHUB_REPOSITORY"]
    hub = GitHubHub(repository)
    url = f"https://github.com/{repository}.git"
    coordinator = Coordinator(hub, History(url), Merges(url), int(os.environ["GITHUB_RUN_ID"]))

    if coordinator.work(time.time() + WORK_MINUTES * 60):
        hub.start_next()


if __name__ == "__main__":
    main()