# The test of one head by one job with a Mac.
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from entry import Entry
from kind import Kind


# The head, and the entry at the place of its log that hands it to the job.
@dataclass(frozen=True)
class Task:
    head: str
    place: int
    entry: Entry

    # A name that no other test has, for the files of this one.
    @property
    def name(self) -> str:
        return f"{self.entry.number}-{self.head[:8]}-{self.place}"

    # The name of the artifact with the result.
    @property
    def result_name(self) -> str:
        return f"result-{self.name}"

    # The name of the log, as a file and as an artifact.
    @property
    def log_name(self) -> str:
        return f"checks-macOS-{self.name}.txt"

    # Writes the task to the file for the later steps of the job.
    def save(self, file: Path) -> None:
        file.write_text(json.dumps([self.head, self.place, self.entry.to_json()]), encoding="utf-8")

    # The task that save wrote to the file.
    @staticmethod
    def load(file: Path) -> "Task":
        head, place, entry = json.loads(file.read_text(encoding="utf-8"))
        return Task(head, place, Entry.from_json(entry))

    # Whether the job still has the head by the logs.
    def is_current(self, logs: Mapping[str, tuple[Entry, ...]]) -> bool:
        return len(logs.get(self.head, ())) == self.place


# The head that the logs hand to the job, or None. The one with the name in done was tested before.
def next_task(logs: Mapping[str, tuple[Entry, ...]], job: tuple[int, int], done: str) -> Task | None:
    handed = (Task(head, len(log), log[-1]) for head, log in logs.items())
    return next((task for task in handed if task.entry.kind is Kind.TAKEN and task.entry.job == job
        and task.name != done), None)


# The name of the log that says that the job gets no further head.
def end_of(job: tuple[int, int]) -> str:
    return f"{job[0]}-{job[1]}"