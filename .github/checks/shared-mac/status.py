# The commit status Checks on macOS of a head, which is the only place that holds the state of its Mac tests.
import re
import time
from dataclasses import dataclass, field

from mark import Mark

PENDING = "pending"
SUCCESS = "success"
FAILURE = "failure"
ERROR = "error"


# GitHub's state, which is pending, success, failure or error, a text, the address to which a click leads, the mark, and
# when the status was written, in seconds since 1970. GitHub keeps the mark as the fragment of the address.
@dataclass(frozen=True)
class Status:
    state: str = ""
    description: str = ""
    address: str = ""
    mark: Mark = Mark.WAITING
    written: float = field(default_factory=time.time, compare=False)

    # The address with the mark.
    @property
    def url(self) -> str:
        return f"{self.address}#{self.mark.value}" if self.mark.value else self.address

    # The status that has the url.
    @staticmethod
    def read(state: str, description: str, url: str, written: float) -> "Status":
        address, _, mark = url.partition("#")
        return Status(state, description, address, Mark(mark), written)

    # The ID of the run in the address. It is the run whose Mac tests or tested the head. For a head that needs no Mac
    # it is the run of the coordinator, and for one whose other test failed it is its Tests run.
    @property
    def run(self) -> int:
        return int(re.search(r"/runs/(\d+)", self.address)[1])