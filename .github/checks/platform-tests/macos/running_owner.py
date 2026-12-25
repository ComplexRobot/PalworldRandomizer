from typing import Protocol

from driver.window_owner import WindowOwner


# The process whose window the accessibility interface reads, which knows whether it still runs.
class RunningOwner(WindowOwner, Protocol):
    # Fails with DriverError once the process ended.
    def require_running(self) -> None: ...
