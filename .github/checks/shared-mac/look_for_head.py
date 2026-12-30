# Usage: python3 -B look_for_head.py, in a job with a Mac before its cleaning, with GH_TOKEN, which may only read, and
# the variables of GitHub Actions in the environment.
# Looks once whether a head waits for this Mac, and sets SHARED_MAC_DONE for the rest of the job when none does, so that
# no Mac cleans itself for nothing.
import os

import folders
from checks import ENCODING
from github_hub import GitHubHub
from handover import end_work
from next_head import is_offered


# Looks for a head after the last test of this Mac, if any.
def main() -> None:
    last_test = folders.LAST_TEST.read_text(encoding=ENCODING) if folders.LAST_TEST.exists() else ""

    if not is_offered(GitHubHub(os.environ["GITHUB_REPOSITORY"]), int(os.environ["GITHUB_RUN_ID"]), last_test):
        end_work()


if __name__ == "__main__":
    main()