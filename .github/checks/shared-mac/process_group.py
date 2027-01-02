# The end of the processes in the group of a process.
import os
import signal
import subprocess
import time

from checks import ENCODING

# The seconds for which end_group waits at most for the killed processes, and those between two looks.
END_SECONDS = 10
POLL_SECONDS = 0.05


# Kills every process in the group of the process, and waits up to END_SECONDS for the end of all of them. Prints those
# that are still there then.
def end_group(process: subprocess.Popen) -> None:
    limit = time.monotonic() + END_SECONDS

    while _kill(process.pid):
        if time.monotonic() >= limit:
            _print_group(process.pid)
            break

        process.poll()
        time.sleep(POLL_SECONDS)

    process.wait()


# Kills the processes of the group. Returns whether it could kill one. It could not when none is there, and neither when
# this user may kill none of those that are there, which a further try would not change.
def _kill(group: int) -> bool:
    try:
        os.killpg(group, signal.SIGKILL)
        return True
    except (ProcessLookupError, PermissionError):
        return False


# Prints the ID and the command of each process of the group.
def _print_group(group: int) -> None:
    # Each column has an option of its own, because ps on macOS takes all that follows an equals sign for a title.
    listed = subprocess.run(["ps", "-A", "-ww", "-o", "pgid=", "-o", "pid=", "-o", "command="], stdout=subprocess.PIPE,
        encoding=ENCODING, errors="replace").stdout

    for line in listed.splitlines():
        number, member = line.split(maxsplit=1)

        if int(number) == group:
            print(f"Still there {END_SECONDS} seconds after the kill: process {member}", flush=True)
