import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path

from driver.clock import Clock
from driver.desktop_app import DesktopApp
from driver.driver_error import DriverError
from driver.error_log import ErrorLog
from driver.synchronizer import wait_until
from linux.app_windows import AppWindows

START_LIMIT_SECONDS = 60
STOP_LIMIT_SECONDS = 10
OUTPUT_NAME = "app"


# The published desktop app as a process that writes its output to a file and its uncaught errors to its error log. A
# start returns once ready takes the app's process id, and fails when the app exits first or ready does not take it
# within 60 seconds of real time.
class LinuxAppProcess(DesktopApp):
    # Runs the executable, keeps its output in the output file and reads the error log. Measures time with the clock and
    # finds the app's window among the windows.
    def __init__(self, executable: Path, error_log: ErrorLog, output: Path, clock: Clock,
        ready: Callable[[int], bool], windows: AppWindows) -> None:
        self._executable = executable
        self._error_log = error_log
        self._output = output
        self._clock = clock
        self._ready = ready
        self._windows = windows
        self._process: subprocess.Popen[bytes] | None = None

    # The id of the app's process. Fails before the start.
    @property
    def process_id(self) -> int:
        if self._process is None:
            raise DriverError("the app has not been started")

        return self._process.pid

    # Starts the app without waiting for its window.
    def launch(self) -> None:
        self._error_log.mark()

        try:
            with self._output.open("wb") as output:
                self._process = subprocess.Popen([self._executable], stdout=output, stderr=subprocess.STDOUT)
        except OSError as error:
            raise DriverError(f"the app {self._executable} could not be started: {error}") from error

    # Starts the app and waits until it is ready.
    def start(self) -> None:
        self.launch()
        wait_until(self._clock, "start the app", "the app ready", lambda: self._ready(self.process_id), bool,
            START_LIMIT_SECONDS, self._require_running)

    # Whether the app's process still runs.
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    # The entries the app added to its error log since its start.
    def new_errors(self) -> tuple[str, ...]:
        return self._error_log.new_entries()

    # The app's output, empty before the first start.
    def logs(self) -> Mapping[str, str]:
        if not self._output.exists():
            return {OUTPUT_NAME: ""}

        try:
            return {OUTPUT_NAME: self._output.read_text(encoding="utf-8", errors="replace")}
        except OSError as error:
            raise DriverError(f"the output {self._output} could not be read: {error}") from error

    # Asks the window manager to minimize the app's window.
    def minimize(self) -> None:
        self._windows.minimize(self.process_id)

    # Asks the window manager to show the app's minimized window again.
    def restore(self) -> None:
        self._windows.restore(self.process_id)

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

    # Fails once the process exited, naming its exit code.
    def _require_running(self) -> None:
        if not self.is_running():
            raise DriverError(f"the app exited with code {self._process.returncode} during its start")
