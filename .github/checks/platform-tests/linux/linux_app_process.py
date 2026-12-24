import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path

from driver.app_process import AppProcess
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.synchronizer import POLL_SECONDS

START_LIMIT_SECONDS = 60
STOP_LIMIT_SECONDS = 10
ENTRY_END = "\n\n\n"
OUTPUT_NAME = "app"


# The published desktop app as a process that writes its output to a file and its uncaught errors to its error log,
# each entry ending in two empty lines. A start returns once ready takes the app's process id, and fails when the app
# exits first or ready does not take it within 60 seconds of real time.
class LinuxAppProcess(AppProcess):
    # Runs the executable, keeps its output in the output file and reads the error log. Measures time with the clock.
    def __init__(self, executable: Path, error_log: Path, output: Path, clock: Clock,
        ready: Callable[[int], bool]) -> None:
        self._executable = executable
        self._error_log = error_log
        self._output = output
        self._clock = clock
        self._ready = ready
        self._process: subprocess.Popen[bytes] | None = None
        self._logged_before = 0

    # The id of the app's process. Fails before the start.
    @property
    def process_id(self) -> int:
        if self._process is None:
            raise DriverError("the app has not been started")

        return self._process.pid

    # Starts the app without waiting for its window.
    def launch(self) -> None:
        self._logged_before = self._error_log.stat().st_size if self._error_log.exists() else 0

        with self._output.open("wb") as output:
            try:
                self._process = subprocess.Popen([self._executable], stdout=output, stderr=subprocess.STDOUT)
            except OSError as error:
                raise DriverError(f"the app {self._executable} could not be started: {error}") from error

    # Starts the app and waits until it is ready.
    def start(self) -> None:
        self.launch()
        self._wait_until_ready()

    # Whether the app's process still runs.
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    # The entries the app added to its error log since its start.
    def new_errors(self) -> tuple[str, ...]:
        if not self._error_log.exists():
            return ()

        with self._error_log.open("rb") as log:
            log.seek(self._logged_before)
            added = log.read().decode("utf-8", errors="replace")

        return tuple(entry.strip() for entry in added.split(ENTRY_END) if entry.strip())

    # The app's output.
    def logs(self) -> Mapping[str, str]:
        text = self._output.read_text(encoding="utf-8", errors="replace") if self._output.exists() else ""
        return {OUTPUT_NAME: text}

    # Asks the app's process to end, kills it when it still runs 10 seconds later, and waits until it is gone.
    def stop(self) -> None:
        if self._process is None:
            return

        if self._process.poll() is None:
            self._process.terminate()

            try:
                self._process.wait(STOP_LIMIT_SECONDS)
            except subprocess.TimeoutExpired:
                self._process.kill()

        self._process.wait()

    # Waits in real seconds until ready takes the process's id. Fails when the process exits first or the limit passed.
    def _wait_until_ready(self) -> None:
        deadline = self._clock.now() + START_LIMIT_SECONDS

        while not self._ready(self.process_id):
            code = self._process.poll()

            if code is not None:
                raise DriverError(f"the app exited with code {code} during its start")

            if self._clock.now() >= deadline:
                raise DriverError(f"the app was not ready within {START_LIMIT_SECONDS} seconds of its start")

            self._clock.sleep(POLL_SECONDS)
