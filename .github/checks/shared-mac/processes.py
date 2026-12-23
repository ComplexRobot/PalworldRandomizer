# The processes of this user, and the end of those that a pull request left behind.
import os
import signal
import subprocess
import time
from dataclasses import dataclass

ROUNDS = 5
ROUND_SECONDS = 1

# The folders of the programs of the system, which macOS starts again by itself.
SYSTEM_FOLDERS = ("/System/", "/usr/libexec/", "/usr/sbin/")
STARTED_WORDS = 5


# One process: its ID, that of its parent, when it started and its command.
@dataclass(frozen=True)
class Process:
    id: int
    parent: int
    started: str
    command: str

    # What tells the process from a later one with the same ID.
    @property
    def key(self) -> str:
        return f"{self.id} {self.started}"


# The processes of this user that have not ended.
def running() -> list[Process]:
    command = ["ps", "-axo", "pid=,ppid=,uid=,stat=,lstart=,command="]
    lines = subprocess.run(command, check=True, stdout=subprocess.PIPE, text=True, errors="replace",
        env={**os.environ, "LC_ALL": "C"}).stdout.splitlines()
    rows = [line.split(None, 4 + STARTED_WORDS) for line in lines]
    return [Process(int(row[0]), int(row[1]), " ".join(row[4:4 + STARTED_WORDS]), row[-1]) for row in rows
        if int(row[2]) == os.getuid() and not row[3].startswith("Z") and row[-1] != " ".join(command)]


# The processes that are neither among the known keys nor this process or one above it.
def left_behind(known: set[str]) -> list[Process]:
    found = {process.id: process for process in running()}
    own = set()
    current = os.getpid()

    while current in found:
        own.add(current)
        current = found[current].parent

    return [process for process in found.values() if process.key not in known and process.id not in own]


# Kills each process that the known keys do not hold, and prints it. Returns those that are still there at the end,
# without the programs of the system.
def end_new(known: set[str]) -> list[Process]:
    for _ in range(ROUNDS):
        for process in left_behind(known):
            print(f"Ending process {process.id}: {process.command[:150]}", flush=True)

            try:
                os.kill(process.id, signal.SIGKILL)
            except (ProcessLookupError, PermissionError) as refusal:
                print(f"It could not be ended: {refusal}", flush=True)

        time.sleep(ROUND_SECONDS)

        if not left_behind(known):
            return []

    return [process for process in left_behind(known) if not process.command.startswith(SYSTEM_FOLDERS)]
