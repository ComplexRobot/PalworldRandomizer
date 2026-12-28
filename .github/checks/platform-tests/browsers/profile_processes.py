import shutil
import subprocess
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path

import psutil

from browsers.browser_processes import BrowserProcesses
from browsers.browser_program import BrowserProgram
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.processes import end_processes, process_text
from driver.synchronizer import POLL_SECONDS

# The file in the profile that takes the standard output and error output of the browser.
OUTPUT_FILE = "output.txt"

STOP_LIMIT_SECONDS = 10


# The processes of a browser program, which the package psutil finds and ends as the tree below the one process that
# start makes. The profile is a temporary folder.
class ProfileProcesses(BrowserProcesses):
    # Runs the program and waits on the clock. Finds with file_holders the ids of the processes that have a file open,
    # by default none, since only Windows refuses to delete an open file.
    def __init__(self, program: BrowserProgram, clock: Clock,
        file_holders: Callable[[Path], tuple[int, ...]] = lambda path: ()) -> None:
        self._program = program
        self._clock = clock
        self._file_holders = file_holders
        self._profile: Path | None = None
        self._process: subprocess.Popen[bytes] | None = None

    # BrowserProcesses: makes a fresh profile. Fails when the system cannot start the executable.
    def start(self, *addresses: str) -> None:
        self._profile = Path(tempfile.mkdtemp(prefix="browser-profile-"))

        for name, text in self._program.settings_files.items():
            file = self._profile / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding="utf-8")

        with (self._profile / OUTPUT_FILE).open("wb") as output:
            try:
                self._process = subprocess.Popen(self._program.command(self._profile, *addresses),
                    stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
            except OSError as error:
                raise DriverError(f"{self._program.executable} could not be started: {error}") from error

    # The id of the one process that start made. Fails when the browser was not started.
    @property
    def process_id(self) -> int:
        if self._process is None:
            raise DriverError("the browser has not been started")

        return self._process.pid

    # The ids of the browser's processes, none when it does not run.
    def ids(self) -> frozenset[int]:
        return frozenset(process.pid for process in self._tree())

    # BrowserProcesses: whether the process that start made still runs.
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    # BrowserProcesses: the output, each log file that the browser made and how the browser ended.
    def logs(self) -> Mapping[str, str]:
        if self._profile is None or self._process is None:
            return {}

        files = [self._profile / name for name in (OUTPUT_FILE, *self._program.log_files)]
        code = self._process.poll()
        return {f"the browser in {file.name}": file.read_text(encoding="utf-8", errors="replace")
            for file in files if file.exists()} | {
            "the browser at its end": "still running" if code is None else f"exited with code {code}"}

    # BrowserProcesses: ends every process and deletes the profile. Fails when a process still runs STOP_LIMIT_SECONDS
    # after it was ended, and when the profile cannot be deleted in that time.
    def stop(self) -> None:
        running = end_processes(self._tree(), STOP_LIMIT_SECONDS)

        if running:
            raise DriverError(f"these processes of the browser still ran {STOP_LIMIT_SECONDS} seconds after their end: "
                f"{running}")

        if self._process is not None:
            self._process.wait()
            self._process = None

        self._delete_profile()

    # The process that start made and every process below it, none when it ended.
    def _tree(self) -> list[psutil.Process]:
        if self._process is None:
            return []

        try:
            root = psutil.Process(self._process.pid)
            return [root, *root.children(recursive=True)]
        except psutil.NoSuchProcess:
            return []

    # Deletes the profile, again until STOP_LIMIT_SECONDS passed while the system still holds one of its files.
    def _delete_profile(self) -> None:
        deadline = self._clock.now() + STOP_LIMIT_SECONDS

        while self._profile is not None:
            try:
                shutil.rmtree(self._profile)
                self._profile = None
            except OSError as error:
                if self._clock.now() >= deadline:
                    raise DriverError(f"the profile {self._profile} could not be deleted: {error}. "
                        f"{self._holders_text(Path(error.filename))}") from error

                self._clock.sleep(POLL_SECONDS)

    # The processes that have the file open, in words, or why the system does not name them, as for a folder.
    def _holders_text(self, file: Path) -> str:
        try:
            holders = [process_text(process_id) for process_id in self._file_holders(file)]
        except DriverError as error:
            return f"The system does not name the processes that have {file.name} open: {error}."

        return f"The system names these processes that have {file.name} open: {'; '.join(holders) or 'none'}."
