# Usage: python3 -B share_macs.py, on Linux in share-macs.yml, with GH_TOKEN and GITHUB_REPOSITORY in the environment.
# Coordinates the Macs until nothing is left to do, or starts the next run when its time is over before that. Fails when
# GitHub refuses that start. Runs no code of a pull request.
import os
import time

from coordinator import Coordinator
from github_hub import GitHubHub
from history import History

# GitHub ends the job after 360 minutes.
WORK_MINUTES = 340


# Coordinates the Macs of the repo.
def main() -> None:
    repository = os.environ["GITHUB_REPOSITORY"]
    hub = GitHubHub(repository)
    coordinator = Coordinator(hub, History(f"https://github.com/{repository}.git"))

    if coordinator.work(time.time() + WORK_MINUTES * 60):
        hub.start_next()


if __name__ == "__main__":
    main()