# What the coordinator asks about the commits of the repo.
from typing import Protocol


# The method raises a SubprocessError when git fails, as it does when GitHub gives no answer.
class CoordinatorHistory(Protocol):
    # The others of the heads that each one contains.
    def below(self, heads: set[str]) -> dict[str, set[str]]: ...
