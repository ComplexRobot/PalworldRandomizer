# The logs of the heads, kept as Git references of the repo. The entry at each place of a log is a reference of its own,
# refs/shared-mac/<head>/<place>, to a blob that holds the entry.
import subprocess
from collections.abc import Iterable
from pathlib import Path

import commands
from entry import Entry

PREFIX = "refs/shared-mac/"
DEFAULT_BRANCH = "refs/default"
NOT_BELOW = 1
GIT_SECONDS = 120


# A copy of the repo's references and of the commits of its branches in a folder, fetched without a token.
class HeadLogs:
    # Makes the copy in the folder unless it holds one.
    def __init__(self, url: str, folder: Path) -> None:
        self._url = url
        self._folder = folder

        if not folder.exists():
            subprocess.run(["git", "init", "--quiet", "--bare", str(folder)], check=True)

    # Fetches the logs as they are now, and with_branches also the branches.
    def fetch(self, with_branches: bool = False) -> None:
        branches = ["+refs/heads/*:refs/heads/*", f"+HEAD:{DEFAULT_BRANCH}"] if with_branches else []
        commands.run(["git", "-C", str(self._folder), "fetch", "--quiet", "--prune", "--no-tags", "--filter=tree:0",
            self._url, f"+{PREFIX}*:{PREFIX}*", *branches], GIT_SECONDS)

    # The log of each name that has one, in the order of the places.
    def read(self) -> dict[str, tuple[Entry, ...]]:
        lines = self._git("for-each-ref", "--format=%(refname) %(objectname)", PREFIX).splitlines()
        blobs: dict[str, dict[int, str]] = {}

        for reference, blob in (line.split() for line in lines):
            name, place = reference.removeprefix(PREFIX).split("/")
            blobs.setdefault(name, {})[int(place)] = blob

        return {name: tuple(Entry.from_json(self._git("cat-file", "blob", places[place])) for place in sorted(places))
            for name, places in blobs.items()}

    # The commits of the branches.
    def branch_heads(self) -> set[str]:
        return set(self._git("for-each-ref", "--format=%(objectname)", "refs/heads/").split())

    # Those of the heads that the head contains and the default branch does not, without the head itself.
    def below(self, head: str, heads: Iterable[str]) -> list[str]:
        return [lower for lower in heads if lower != head and self._contains(head, lower)
            and not self._contains(DEFAULT_BRANCH, lower)]

    # Whether the upper commit contains the lower one.
    def _contains(self, upper: str, lower: str) -> bool:
        answer = subprocess.run(["git", "-C", str(self._folder), "merge-base", "--is-ancestor", lower, upper])

        if answer.returncode not in (0, NOT_BELOW):
            raise subprocess.CalledProcessError(answer.returncode, answer.args)

        return answer.returncode == 0

    # What git printed for the arguments in the copy.
    def _git(self, *arguments: str) -> str:
        return subprocess.run(["git", "-C", str(self._folder), *arguments], check=True, stdout=subprocess.PIPE,
            text=True).stdout