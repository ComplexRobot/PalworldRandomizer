from pathlib import Path

from driver.app_data import error_log_path
from driver.driver_error import DriverError

ENTRY_END = "\n\n\n"


# The app's error log, a file to which the app appends one entry for each uncaught error, each entry ending in two
# empty lines.
class ErrorLog:
    # Reads the log at the path.
    def __init__(self, path: Path) -> None:
        self._path = path
        self._start = 0

    # Marks the end of the log as it is now, so that new_entries returns only the entries added after it.
    def mark(self) -> None:
        try:
            self._start = self._path.stat().st_size if self._path.is_file() else 0
        except OSError as error:
            raise DriverError(f"the length of the error log {self._path} could not be read: {error}") from error

    # The entries added since the mark, oldest first.
    def new_entries(self) -> tuple[str, ...]:
        if not self._path.is_file():
            return ()

        try:
            with self._path.open("rb") as log:
                log.seek(self._start)
                added = log.read().decode("utf-8", errors="replace")
        except OSError as error:
            raise DriverError(f"the error log {self._path} could not be read: {error}") from error

        return tuple(entry.strip() for entry in added.split(ENTRY_END) if entry.strip())


# The error log of the desktop app, marked at its end as it is now.
def marked_error_log() -> ErrorLog:
    log = ErrorLog(error_log_path())
    log.mark()
    return log
