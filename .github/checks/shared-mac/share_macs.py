# Usage: python3 -B share_macs.py, on Linux in share-macs.yml, with GH_TOKEN and GITHUB_REPOSITORY in the environment.
# Coordinates the Macs until nothing is left to do. Runs no code of a pull request.
import os
import time

from coordinator import Coordinator
from github_hub import GitHubHub

# GitHub ends the job after 360 minutes.
WORK_MINUTES = 340

hub = GitHubHub(os.environ["GITHUB_REPOSITORY"])

if Coordinator(hub).work(time.time() + WORK_MINUTES * 60):
    hub.start_next()

print(f"Sent {hub.requests} requests to GitHub's REST API and {hub.queries} to its GraphQL API.")