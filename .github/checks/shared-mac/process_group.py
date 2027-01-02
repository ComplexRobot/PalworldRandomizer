# The end of a process with all that it started.
import os
import signal
import subprocess
import time

# The seconds for which end_group waits at most for the killed processes, and those between two looks.
END_SECONDS = 10
POLL_SECONDS = 0.05


# Kills every process in the group of the process, and waits up to END_SECONDS for the end of all of them.
def end_group(process: subprocess.Popen) -> None:
    limit = time.monotonic() + END_SECONDS

    while _kill(process.pid) and time.monotonic() < limit:
        process.poll()
        time.sleep(POLL_SECONDS)

    process.wait()


# Kills the processes of the group. Returns whether one was there.
def _kill(group: int) -> bool:
    try:
        os.killpg(group, signal.SIGKILL)
        return True
    except (ProcessLookupError, PermissionError):
        return False
