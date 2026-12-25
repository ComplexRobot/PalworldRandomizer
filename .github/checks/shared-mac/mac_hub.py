# What a Mac reads from GitHub.
from pathlib import Path
from typing import Protocol

from pull_request import PullRequest


# Each method raises a SubprocessError when GitHub refuses the answer or gives none.
class MacHub(Protocol):
    # The open pull requests of this repo's branches, without those of forks.
    def pull_requests(self) -> list[PullRequest]: ...

    # Whether the run ended.
    def has_ended(self, run: int) -> bool: ...

    # The ID of the run's artifact with the name that GitHub still has, or None.
    def artifact(self, run: int, name: str) -> int | None: ...

    # Downloads the run's artifact with the name into the folder.
    def download(self, run: int, name: str, folder: Path) -> None: ...