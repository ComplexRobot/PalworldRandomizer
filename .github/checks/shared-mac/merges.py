# Which heads need no Mac, by the files that their pull requests change and by the files that a change of the list gives
# to the tests on macOS or takes from them.
from pathlib import Path

from checks import GROUP, explanation, files_and_patterns, needed_groups
from coordinator_merges import CoordinatorMerges
from git import fetch, git, start_bare_repo
from pull_request import PullRequest

# The merges of all open pull requests into their base branches, which GitHub makes.
MERGE_REFS = "refs/pull/*/merge"


# A copy of GitHub's merges with both parents, whose files come from the repo at the url only when they are read.
class Merges(CoordinatorMerges):
    # Starts an empty copy of the repo at the url. Knows no merge yet.
    def __init__(self, url: str) -> None:
        self._url = url
        self._temporary = start_bare_repo()
        self._folder = Path(self._temporary.name)
        self._needed: dict[str, bool] = {}

        # Git fails when GitHub sends less than 1,000 bytes per second for a minute, and does not wait without an end.
        for name, value in (("Limit", "1000"), ("Time", "60")):
            git(self._folder, "config", f"http.lowSpeed{name}", value)

    # The heads of the pull requests that change neither a file which the tests on macOS use nor whether they use one. A
    # head that GitHub has not merged yet is not among them, because GitHub shows no merge for it, or still that of an
    # older head.
    def unneeded(self, pull_requests: list[PullRequest]) -> list[str]:
        if not pull_requests:
            return []

        # Git fails when the repo has none of the refs, as before the first merge, so HEAD comes with them.
        fetch(self._folder, "--depth=2", "--filter=blob:none", self._url, "HEAD", f"+{MERGE_REFS}:{MERGE_REFS}")
        listed = git(self._folder, "for-each-ref", "--format=%(refname) %(parent) %(objectname)").splitlines()
        merges = {(ref, head): merge for ref, _, head, merge in map(str.split, listed)}
        found = [(each, merges.get((MERGE_REFS.replace("*", str(each.number)), each.head))) for each in pull_requests]
        return [each.head for each, merge in found if merge is not None and not self._needs_mac(each, merge)]

    # Whether the merge changes a file that the tests on macOS use by the list of its first parent or by its own, or
    # changes whether they use a file. Prints why at the first look. When either list cannot be read, every changed file
    # counts as used.
    def _needs_mac(self, pull_request: PullRequest, merge: str) -> bool:
        if merge not in self._needed:
            print(f"#{pull_request.number} at {pull_request.head}, merged as {merge}:", flush=True)
            used, patterns = files_and_patterns(GROUP, *needed_groups(self._folder, merge))
            self._needed[merge] = bool(used)
            print(explanation(GROUP, used, patterns), flush=True)

        return self._needed[merge]
