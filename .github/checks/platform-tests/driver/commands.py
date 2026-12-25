import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path

from driver.driver_error import DriverError


# Runs the command, in the environment if one is given, and returns what it printed. Fails with a DriverError that holds
# what it printed as its error when the command cannot start, exits with another code than 0 or takes longer than the
# limit.
def run_command(command: Sequence[str | Path], limit_seconds: float,
    environment: Mapping[str, str] | None = None) -> str:
    try:
        return subprocess.run(command, capture_output=True, check=True, env=environment, text=True,
            timeout=limit_seconds).stdout
    except subprocess.CalledProcessError as error:
        raise DriverError(f"the command {command[0]} exited with code {error.returncode}: {error.stderr.strip()}") \
            from error
    except subprocess.TimeoutExpired as error:
        raise DriverError(f"the command {command[0]} still ran after {limit_seconds} seconds") from error
    except OSError as error:
        raise DriverError(f"the command {command[0]} could not be started: {error}") from error
