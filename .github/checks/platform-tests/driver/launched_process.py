import subprocess
import tempfile
from pathlib import Path

from driver.driver_error import DriverError

STOP_SECONDS = 10


# One executable started with its output, standard output and standard error together, in a file of its own.
class LaunchedProcess:
    # Starts the executable at the path with the arguments when start is called.
    def __init__(self, executable: Path, arguments: tuple[str, ...] = ()) -> None:
        self._command = [executable, *arguments]
        self._process: subprocess.Popen[bytes] | None = None
        self._output = Path(tempfile.mkdtemp(prefix="launched-"), "output.txt")

    # Starts the executable, on Windows with how the system shows its window when startup says so.
    def start(self, startup: "subprocess.STARTUPINFO | None" = None) -> None:
        try:
            with self._output.open("wb") as output:
                self._process = subprocess.Popen(self._command, stdin=subprocess.DEVNULL, stdout=output,
                    stderr=subprocess.STDOUT, startupinfo=startup)
        except OSError as error:
            raise DriverError(f"the system could not start {self._command[0]}: {error}") from error

    # The process id.
    @property
    def process_id(self) -> int:
        return self._started().pid

    # The exit code, or None while the process runs.
    def exit_code(self) -> int | None:
        return self._started().poll()

    # Whether the process started and still runs.
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    # Fails once the process ended, naming its exit code.
    def require_running(self) -> None:
        code = self.exit_code()

        if code is not None:
            raise DriverError(f"the app exited with code {code}")

    # The output so far, empty before the first start.
    def output(self) -> str:
        if not self._output.is_file():
            return ""

        try:
            return self._output.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            raise DriverError(f"the output {self._output} could not be read: {error}") from error

    # Waits until the process ended by itself and returns its exit code. Fails when it still runs after the limit.
    def wait(self, limit_seconds: float) -> int:
        try:
            return self._started().wait(limit_seconds)
        except subprocess.TimeoutExpired as error:
            raise DriverError(f"{self._command[0]} still ran after {limit_seconds} seconds") from error

    # Asks the process to end, and kills it when it still runs after STOP_SECONDS. Fails when it runs as long again.
    # Does nothing for a process that already exited or never started.
    def stop(self) -> None:
        if not self.is_running():
            return

        self._process.terminate()

        try:
            self._process.wait(STOP_SECONDS)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self.wait(STOP_SECONDS)

    # The process. Fails before the start.
    def _started(self) -> subprocess.Popen[bytes]:
        if self._process is None:
            raise DriverError("the app was never started")

        return self._process
