# What a Mac reads from GitHub.
from typing import Protocol

from mac_run import MacRun
from pull_request import PullRequest


# Each method raises a SubprocessError when GitHub refuses the answer or gives none.
class MacHub(Protocol):
    # The run of mac-tests.yml with the ID.
    def run(self, run: int) -> MacRun: ...

    # The open pull requests of this repo's branches, without those of forks.
    def pull_requests(self) -> list[PullRequest]: ...