from collections.abc import Mapping, Sequence
from pathlib import Path

from driver.commands import run_command
from driver.driver_error import DriverError

LIMIT_SECONDS = 60


# The version of the executable, the last word that the command prints, which runs in the environment if one is given.
# Fails when the command does or prints nothing.
def printed_version(executable: Path, command: Sequence[str | Path],
    environment: Mapping[str, str] | None = None) -> str:
    try:
        words = run_command(command, LIMIT_SECONDS, environment).split()
    except DriverError as error:
        raise DriverError(f"the version of {executable} could not be read: {error}") from error

    if not words:
        raise DriverError(f"{executable} names no version")

    return words[-1]
