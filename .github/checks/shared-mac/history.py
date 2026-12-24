# Which heads contain which.
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import commands

GIT_SECONDS = 120


# A copy of the commits of the repo at the url, without their files, which grows when a new head comes.
class History:
    # Starts an empty copy of the repo at the url.
    def __init__(self, url: str) -> None:
        self._url = url
        self._folder = TemporaryDirectory()
        self._heads: set[str] = set()
        self._git("init", "--quiet", "--bare")

    # The others of the heads that each one contains.
    def below(self, heads: set[str]) -> dict[str, set[str]]:
        if heads - self._heads:
            commands.run(["git", "-C", self._folder.name, "fetch", "--quiet", "--no-tags", "--filter=tree:0", self._url,
                *sorted(heads)], GIT_SECONDS)
            self._heads |= heads

        return {head: heads.intersection(self._git("rev-list", head).split()) - {head} for head in heads}

    # What git printed for the arguments in the copy.
    def _git(self, *arguments: str) -> str:
        return subprocess.run(["git", "-C", Path(self._folder.name), *arguments], check=True, stdout=subprocess.PIPE,
            text=True).stdout