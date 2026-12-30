# The processes of this user, and the end of those that a pull request left behind.
import os
import time

import psutil

ROUNDS = 5
ROUND_SECONDS = 1

# The folders of the programs of the system, which macOS starts again by itself.
SYSTEM_FOLDERS = ("/System/", "/usr/libexec/", "/usr/sbin/")


# The processes of this user that have not ended.
def running() -> list[psutil.Process]:
    listed = psutil.process_iter(["uids", "status", "create_time", "exe", "cmdline"])
    return [process for process in listed if process.info["uids"] is not None
        and process.info["uids"].real == os.getuid() and process.info["status"] != psutil.STATUS_ZOMBIE]


# What tells the process from a later one with the same ID.
def key(process: psutil.Process) -> str:
    return f"{process.pid} {process.info['create_time']}"


# The processes that are neither among the known keys nor this process or one above it.
def left_behind(known: set[str]) -> list[psutil.Process]:
    own = {os.getpid(), *(parent.pid for parent in psutil.Process().parents())}
    return [process for process in running() if key(process) not in known and process.pid not in own]


# Kills each process that the known keys do not hold, and prints it. Returns the commands of those that are still there
# at the end, without the programs of the system.
def end_new(known: set[str]) -> list[str]:
    for _ in range(ROUNDS):
        for process in left_behind(known):
            print(f"Ending process {process.pid}: {command(process)[:150]}", flush=True)

            try:
                process.kill()
            except psutil.Error as refusal:
                print(f"It could not be ended: {refusal}", flush=True)

        time.sleep(ROUND_SECONDS)

        if not left_behind(known):
            return []

    return [command(process) for process in left_behind(known)
        if not (process.info["exe"] or "").startswith(SYSTEM_FOLDERS)]


# The command of the process.
def command(process: psutil.Process) -> str:
    return " ".join(process.info["cmdline"] or [process.info["exe"] or ""])