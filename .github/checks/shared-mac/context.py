# What the scripts of the shared Mac read from the environment of their job, and the files that they hand to each other.
import json
import os
import time
from pathlib import Path

from github_hub import GitHubHub

FOLDER = Path.home() / "shared-mac"
TASK = FOLDER / "task.json"
RESULT = FOLDER / "result.json"
STARTED = FOLDER / "started.txt"

# The checkout and the temporary folder of the pull request in test.
CHECKOUT = FOLDER / "checkout"
TEMP = FOLDER / "temp"

# What Cargo compiled, which mac-tests.yml keeps in the cache of GitHub Actions.
CRATES = FOLDER / "crates"

# GitHub ends a job after 360 minutes. The job starts no test that could run past this number.
JOB_MINUTES = 350

# The minutes after which the test of one pull request ends as failed. The longest green one of 2026-12-22 and 23 took
# 16 minutes.
TEST_MINUTES = int(os.environ.get("TEST_MINUTES", "45"))


# The repo with the branch whose pull requests share the Macs, for the token.
def hub(token: str) -> GitHubHub:
    return GitHubHub(os.environ["GITHUB_REPOSITORY"], os.environ["BASE"], FOLDER / "repo.git", token)


# The run and the attempt of this job.
def job() -> tuple[int, int]:
    return int(os.environ["GITHUB_RUN_ID"]), int(os.environ["GITHUB_RUN_ATTEMPT"])


# The time in seconds since 1970 after which no test may start, by the start of the job in STARTED.
def last_start() -> float:
    return float(STARTED.read_text()) + (JOB_MINUTES - TEST_MINUTES) * 60


# Writes the time as the start of the job.
def note_start() -> None:
    FOLDER.mkdir(exist_ok=True)
    STARTED.write_text(str(time.time()))


# Hands the output with the name to the later steps.
def set_output(name: str, value: object) -> None:
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as outputs:
        outputs.write(f"{name}={value}\n")


# What the JSON file holds.
def read(file: Path) -> dict:
    return json.loads(file.read_text(encoding="utf-8"))


# Writes the fields as JSON into the file.
def write(file: Path, **fields: object) -> None:
    file.write_text(json.dumps(fields), encoding="utf-8")
