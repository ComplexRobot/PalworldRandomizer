import subprocess
import tempfile
from pathlib import Path

from driver.driver_error import DriverError

STOP_SECONDS = 10


# One executable started with its output, standard output and standard error together, in a file of its own.
class LaunchedProcess:
    # Starts the executable at the path with the arguments when start is called.
    def __init__(self, executable: Path, arguments: tuple[str, ...]) -> None:
        self._executable = executable
        self._arguments = arguments
        self._process: subprocess.Popen[bytes] | None = None
        self._output = Path(tempfile.mkdtemp()) / "output.txt"

    # Starts the executable in its own folder.
    def start(self) -> None:
        if not self._executable.is_file():
            raise DriverError(f"no executable at {self._executable}")

        try:
            with self._output.open("wb") as output:
                self._process = subprocess.Popen([str(self._executable), *self._arguments], cwd=self._executable.parent,
                    stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        except OSError as error:
            raise DriverError(f"the system could not start {self._executable}: {error}") from error

    # The process id.
    @property
    def process_id(self) -> int:
        if self._process is None:
            raise DriverError("the app was never started")

        return self._process.pid

    # The exit code, or None while the process runs.
    def exit_code(self) -> int | None:
        if self._process is None:
            raise DriverError("the app was never started")

        return self._process.poll()

    # The output so far.
    def output(self) -> str:
        if not self._output.is_file():
            return ""

        try:
            return self._output.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            raise DriverError(f"the output {self._output} could not be read: {error}") from error

    # Asks the process to end, and kills it when it still runs after STOP_SECONDS. Does nothing for a process that
    # already exited or never started.
    def stop(self) -> None:
        if self._process is None or self._process.poll() is not None:
            return

        self._process.terminate()

        try:
            self._process.wait(STOP_SECONDS)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()
