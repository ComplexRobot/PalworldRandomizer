# An entry in the log of a head, as JSON keeps it.
import json
from dataclasses import dataclass

from kind import Kind


# One entry. The run and its attempt name the job with the Mac for which it was written, and the seconds since 1970 make
# each entry differ from every other of the same job. A result has a description and the address of its log. The entry
# that hands a head to a job names its pull request, the base branch of that and its Tests run.
@dataclass(frozen=True)
class Entry:
    kind: Kind
    run: int
    attempt: int
    written: float
    description: str = ""
    url: str = ""
    number: int = 0
    base: str = ""
    tests_run: int = 0

    # The entry as JSON.
    def to_json(self) -> str:
        return json.dumps({**vars(self), "kind": self.kind.value}, sort_keys=True)

    # The entry that to_json wrote.
    @staticmethod
    def from_json(text: str) -> "Entry":
        fields = json.loads(text)
        return Entry(**{**fields, "kind": Kind(fields["kind"])})

    # The run and the attempt of the job for which the entry was written.
    @property
    def job(self) -> tuple[int, int]:
        return self.run, self.attempt