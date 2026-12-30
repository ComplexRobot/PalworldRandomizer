# Which heads contain which.
from pathlib import Path
from tempfile import TemporaryDirectory

from coordinator_history import CoordinatorHistory
from git import fetch, git


# A copy of the commits of the repo at the url, without their files, which grows when a new head comes.
class History(CoordinatorHistory):
    # Starts an empty copy of the repo at the url.
    def __init__(self, url: str) -> None:
        self._url = url
        self._temporary = TemporaryDirectory()
        self._folder = Path(self._temporary.name)
        self._heads: set[str] = set()
        git(self._folder, "init", "--quiet", "--bare")

    # The others of the heads that each one contains.
    def below(self, heads: set[str]) -> dict[str, set[str]]:
        if heads - self._heads:
            fetch(self._folder, "--filter=tree:0", self._url, *sorted(heads))
            self._heads |= heads

        return {head: heads.intersection(git(self._folder, "rev-list", head).split()) - {head} for head in heads}