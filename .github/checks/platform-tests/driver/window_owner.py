from typing import Protocol


# The process whose window the readers read.
class WindowOwner(Protocol):
    # The process id. Fails before the process started.
    @property
    def process_id(self) -> int: ...
