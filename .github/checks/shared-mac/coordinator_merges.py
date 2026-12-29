# What the coordinator asks about the merges of the pull requests.
from typing import Protocol

from pull_request import PullRequest


# The method raises a SubprocessError when git fails, as it does when GitHub gives no answer.
class CoordinatorMerges(Protocol):
    # The heads of the pull requests that GitHub has merged and that change neither a file which the tests on macOS use
    # nor whether they use one.
    def unneeded(self, pull_requests: list[PullRequest]) -> list[str]: ...
