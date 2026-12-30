# Runs programs that talk to GitHub, and tries again when GitHub or the network fails.
import subprocess
import time
from collections.abc import Callable

# The seconds before each further try, five minutes in all.
PAUSES = (10, 20, 40, 80, 160)

# The errors of a command that failed, ended at its limit or could not start.
FAULTS = (subprocess.SubprocessError, OSError)


# What the command printed. Each try ends after the seconds. Tries again after a failure, unless is_final says that a
# further try would fail as well, and raises the failure of the last try.
def run(command: list[str], seconds: float, is_final: Callable[[Exception], bool] = lambda _: False) -> str:
    for pause in PAUSES:
        try:
            return _run_once(command, seconds)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as failure:
            if is_final(failure):
                print(f"{command[0]} was refused: {failure.stderr}", flush=True)
                raise

            print(f"{command[0]} failed and is tried again after {pause} s: {failure.stderr}", flush=True)

        time.sleep(pause)

    return _run_once(command, seconds)


# What the command printed, which must end within the seconds and without an error.
def _run_once(command: list[str], seconds: float) -> str:
    return subprocess.run(command, check=True, capture_output=True, text=True, timeout=seconds).stdout