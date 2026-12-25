# Which heads contain which.
from pathlib import Path
from tempfile import TemporaryDirectory

import commands
from git import GIT_SECONDS, git


# A copy of the commits of the repo at the url, without their files, which grows when a new head comes.
class History:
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
            commands.run(["git", "-C", str(self._folder), "fetch", "--quiet", "--no-tags", "--filter=tree:0", self._url,
                *sorted(heads)], GIT_SECONDS)
            self._heads |= heads

        return {head: heads.intersection(git(self._folder, "rev-list", head).split()) - {head} for head in heads}