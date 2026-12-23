# An entry in the log of a head, as JSON keeps it.
import json
from dataclasses import dataclass

from kind import Kind


# One entry. The run and its attempt name the job that wrote it. The seconds since 1970 make each entry differ from
# every other of the same job. A result has a description and the address of its log, and names the failed pull request
# below the head by its number if that decided it.
@dataclass(frozen=True)
class Entry:
    kind: Kind
    run: int
    attempt: int
    written: float
    description: str = ""
    url: str = ""
    failed_below: int = 0

    # The entry as JSON.
    def to_json(self) -> str:
        return json.dumps({**vars(self), "kind": self.kind.value}, sort_keys=True)

    # The entry that to_json wrote.
    @staticmethod
    def from_json(text: str) -> "Entry":
        fields = json.loads(text)
        return Entry(**{**fields, "kind": Kind(fields["kind"])})

    # The run and the attempt of the job that wrote the entry.
    @property
    def job(self) -> tuple[int, int]:
        return self.run, self.attempt
