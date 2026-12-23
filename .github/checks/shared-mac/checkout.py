# The checkout of a pull request as actions/checkout makes it for a Tests run: GitHub's merge of the head into the base
# branch, without a token.
import os
import subprocess
import time
from pathlib import Path

TRIES = 5
RETRY_SECONDS = 20
GIT_SECONDS = 300


# GitHub had no merge of the head.
class CheckoutFailed(Exception):
    pass


# Checks out GitHub's merge of the head, which must be that of the pull request with the number, into the folder. GitHub
# makes the merge anew a moment after each push, so it is asked TRIES times.
def check_out(number: int, head: str, folder: Path) -> None:
    folder.mkdir(parents=True)
    git(folder, "init", "--quiet")
    git(folder, "remote", "add", "origin", f"https://github.com/{os.environ['GITHUB_REPOSITORY']}.git")

    for tried in range(1, TRIES + 1):
        fetched = subprocess.run(["git", "-C", str(folder), "fetch", "--quiet", "--no-tags", "--depth=2", "origin",
            f"refs/pull/{number}/merge"], timeout=GIT_SECONDS)

        if fetched.returncode == 0 and git(folder, "rev-parse", "FETCH_HEAD^2") == head:
            git(folder, "checkout", "--quiet", "--detach", "FETCH_HEAD")
            print(f"Checked out {git(folder, 'log', '-1', '--format=%H, %s')}.", flush=True)
            return

        print(f"GitHub's merge of #{number} is not that of {head}. Try {tried} of {TRIES}.", flush=True)
        time.sleep(RETRY_SECONDS)

    raise CheckoutFailed(f"GitHub has no merge of the head of #{number} into its base branch")


# What git printed for the arguments in the folder.
def git(folder: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(folder), *arguments], check=True, stdout=subprocess.PIPE, text=True,
        timeout=GIT_SECONDS).stdout.strip()
