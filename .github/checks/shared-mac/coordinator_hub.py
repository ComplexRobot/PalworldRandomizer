# What the coordinator reads from GitHub and writes there.
from typing import Protocol

from mac_run import MacRun
from pull_request import PullRequest
from status import Status


# Each method raises a SubprocessError when GitHub refuses the request or gives no answer.
class CoordinatorHub(Protocol):
    # The address of a run without its ID.
    run_url: str

    # The newest runs that ask for a Mac, and every one in progress.
    def runs(self) -> list[MacRun]: ...

    # The open pull requests of this repo's branches, without those of forks.
    def pull_requests(self) -> list[PullRequest]: ...

    # Whether the job of the run got a machine.
    def has_machine(self, run: int) -> bool: ...

    # Whether the run ended.
    def has_ended(self, run: int) -> bool: ...

    # The ID of the run's artifact with the name that GitHub still has, or None.
    def artifact(self, run: int, name: str) -> int | None: ...

    # What the Mac handed over for the head that it tests, and whether it takes no further one, or None.
    def result(self, pull_request: PullRequest) -> tuple[Status, bool] | None: ...

    # Shows the status at the head.
    def show(self, head: str, status: Status) -> None: ...

    # Cancels the run, which waits for a Mac that no head needs.
    def cancel(self, run: int) -> None: ...

    # Asks for a Mac for the head, whose last request is the given one, if any.
    def ask(self, head: str, request: MacRun | None) -> None: ...