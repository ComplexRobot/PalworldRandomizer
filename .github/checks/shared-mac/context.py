# What the scripts of the shared Mac read from the environment of their job, and the files that the steps on the Mac
# hand to each other.
import os
from pathlib import Path

from github_hub import RESULT_FILE, GitHubHub

FOLDER = Path.home() / "shared-mac"
TASK = FOLDER / "task.json"
RESULT = FOLDER / RESULT_FILE

# The checkout and the temporary folder of the pull request in test.
CHECKOUT = FOLDER / "checkout"
TEMP = FOLDER / "temp"

# What Cargo compiled for the pull requests that this Mac tested before.
CRATES = FOLDER / "crates"

# The minutes after which a Mac without a task ends. The task comes from a job on Linux, and of the 6,071 Linux jobs of
# 2026-12-22 and 23 96 % got their machine within 20 minutes.
WAIT_MINUTES = int(os.environ.get("WAIT_MINUTES", "20"))

# The minutes after which the test of one pull request ends as failed. The longest green one of 2026-12-22 and 23 took
# 16 minutes.
TEST_MINUTES = int(os.environ.get("TEST_MINUTES", "45"))


# The repo in which the scripts run, with the further arguments of GitHubHub.
def hub(**arguments: int) -> GitHubHub:
    FOLDER.mkdir(exist_ok=True)
    return GitHubHub(os.environ["GITHUB_REPOSITORY"], FOLDER / "repo.git", **arguments)


# The run and the attempt of this job.
def job() -> tuple[int, int]:
    return int(os.environ["GITHUB_RUN_ID"]), int(os.environ["GITHUB_RUN_ATTEMPT"])


# Hands the value with the name to the later steps, through the file that the variable of GitHub Actions names.
def hand_over(variable: str, name: str, value: object) -> None:
    with open(os.environ[variable], "a", encoding="utf-8") as file:
        file.write(f"{name}={value}\n")