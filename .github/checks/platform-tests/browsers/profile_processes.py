import shutil
import subprocess
import tempfile
from collections.abc import Mapping
from pathlib import Path

import psutil

from browsers.browser_processes import BrowserProcesses
from browsers.browser_program import BrowserProgram
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.synchronizer import POLL_SECONDS

# The file in the profile that takes the standard output and error output of the browser.
OUTPUT_FILE = "output.txt"

OPEN_LIMIT_SECONDS = 30
STOP_LIMIT_SECONDS = 10


# The processes of a browser program, which the package psutil finds and ends as the tree below the one process that
# start makes. The profile is a temporary folder.
class ProfileProcesses(BrowserProcesses):
    # Runs the program and waits on the clock.
    def __init__(self, program: BrowserProgram, clock: Clock) -> None:
        self._program = program
        self._clock = clock
        self._profile: Path | None = None
        self._process: subprocess.Popen[bytes] | None = None

    # BrowserProcesses: fails when the system cannot start the executable.
    def start(self, address: str) -> None:
        self._profile = Path(tempfile.mkdtemp(prefix="browser-profile-"))

        for name, text in self._program.settings_files.items():
            file = self._profile / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding="utf-8")

        with (self._profile / OUTPUT_FILE).open("wb") as output:
            try:
                self._process = subprocess.Popen(self._program.command(self._profile, address),
                    stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
            except OSError as error:
                raise DriverError(f"{self._program.executable} could not be started: {error}") from error

    # BrowserProcesses: fails when the browser was not started, when the command that hands the address to it fails and
    # when that command still runs after OPEN_LIMIT_SECONDS.
    def open_tab(self, address: str) -> None:
        if self._profile is None:
            raise DriverError("the browser was not started")

        try:
            subprocess.run(self._program.command(self._profile, address), stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=OPEN_LIMIT_SECONDS, check=True)
        except (OSError, subprocess.SubprocessError) as error:
            raise DriverError(f"the browser took no address for a new tab: {error}") from error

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

    # BrowserProcesses: fails when a process still runs STOP_LIMIT_SECONDS after it was ended, and when the profile
    # cannot be deleted in that time.
    def stop(self) -> None:
        processes = self._tree()

        for process in processes:
            try:
                process.kill()
            except psutil.NoSuchProcess:
                continue

        _, running = psutil.wait_procs(processes, timeout=STOP_LIMIT_SECONDS)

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
                    raise DriverError(f"the profile {self._profile} could not be deleted: {error}") from error

                self._clock.sleep(POLL_SECONDS)
