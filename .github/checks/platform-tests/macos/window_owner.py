from typing import Protocol


# The process whose window the accessibility interface reads: its id, and its exit code once it exited.
class WindowOwner(Protocol):
    # The process id.
    @property
    def process_id(self) -> int: ...

    # The exit code, or None while the process runs or when another process watches it.
    def exit_code(self) -> int | None: ...
