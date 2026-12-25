from collections.abc import Mapping

from driver.clock import Clock
from driver.desktop_app import DesktopApp
from driver.error_log import ErrorLog
from driver.launched_process import LaunchedProcess

# The seconds in which the app has to show its window.
START_SECONDS = 60


# The published desktop app as one process. Its uncaught errors are the entries it adds to its error log after the
# start, and its output is what it writes to standard output and standard error. Each system's driver extends it.
class LaunchedDesktopApp(DesktopApp):
    # Runs the process, reads the error log and waits on the clock.
    def __init__(self, process: LaunchedProcess, error_log: ErrorLog, clock: Clock) -> None:
        self._process = process
        self._error_log = error_log
        self._clock = clock

    # The id of the app's process. Fails before the start.
    @property
    def process_id(self) -> int:
        return self._process.process_id

    # DesktopApp: marks the end of the error log first.
    def launch(self) -> None:
        self._error_log.mark()
        self._process.start()

    # AppProcess: whether the process runs.
    def is_running(self) -> bool:
        return self._process.is_running()

    # AppProcess: the entries the app added to its error log since its start.
    def new_errors(self) -> tuple[str, ...]:
        return self._error_log.new_entries()

    # AppProcess: the app's output.
    def logs(self) -> Mapping[str, str]:
        return {"app": self._process.output()}

    # AppProcess: ends the process.
    def stop(self) -> None:
        self._process.stop()
