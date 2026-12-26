# Saves what each process of the running desktop app does, for a developer who looks for the cause of a failed test.
import contextlib
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import psutil

from desktop.app_processes import KIND_ARGUMENT, PAGE_ARGUMENT, process_label, whole_apps
from driver.desktop_executable import desktop_executable
from driver.driver_error import DriverError
from driver.systems import MAC, WINDOWS

# The seconds in which the programs that save the processes have to end.
LIMIT_SECONDS = 60

# The debugger of the Windows SDK.
WINDOWS_DEBUGGER = Path(r"C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe")

# The folder in which the hosted Linux machines have the debugger of LLVM, with its version in the name.
LINUX_PROGRAMS = Path("/usr/bin")


# Saves the state of every app of DESKTOP_APP that runs, and the app itself, whose exact build a debugger needs, into
# the folder that APP_STATE names. Returns the names of the files, or that an earlier failed test had its turn, because
# the first one alone saves the state. Fails when no app runs, and when the system cannot save it.
def save_app_state() -> str:
    folder = Path(os.environ["APP_STATE"]).resolve()
    executable = desktop_executable()

    if folder.exists():
        return f"None, because the first failed test alone saves the state, in {folder}."

    try:
        labels = {process_label(process): process for process in whole_apps(executable)}

        if not labels:
            raise DriverError("no app runs")

        folder.mkdir(parents=True)
        shutil.copy(executable, folder)
        failures = _run_all({label: _command(process.pid, label) for label, process in labels.items()}, folder)
        files = [file.name for file in sorted(folder.iterdir())]
    except (OSError, psutil.Error) as error:
        raise DriverError(f"the state of the app could not be saved: {error}") from error

    return "\n".join([f"{folder}: {', '.join(files)}", *failures])


# The command that saves the state of the process with the id. On Windows it writes a dump with the label as its name,
# which holds the stacks and times of all threads. That of a page also holds the memory that is its own, because the
# names of its functions stand only there, and not the code of WebView2, which would be ten times as large. On the other
# systems it prints the stacks of all threads, as root, whom alone they let read another process.
def _command(process_id: int, label: str) -> list[str | Path]:
    if sys.platform == WINDOWS:
        content = "/mwt" if PAGE_ARGUMENT.removeprefix(KIND_ARGUMENT) in label else "/mt"
        return [WINDOWS_DEBUGGER, "-pv", "-p", str(process_id), "-c", f".dump {content} {label}.dmp; q"]

    if sys.platform == MAC:
        return ["sudo", "sample", str(process_id), "1"]

    debugger = max(LINUX_PROGRAMS.glob("lldb-[0-9]*"), default=LINUX_PROGRAMS / "lldb")
    return ["sudo", debugger, "--batch", "--attach-pid", str(process_id), "--one-line", "thread backtrace all"]


# Runs the commands at the same time in the folder, each with its output in a text file named for its label, and returns
# what went wrong. Ends those that still run after LIMIT_SECONDS, except for a program of root, which goes on.
def _run_all(commands: dict[str, list[str | Path]], folder: Path) -> list[str]:
    deadline = time.monotonic() + LIMIT_SECONDS
    failures = []
    running = {}

    for label, command in commands.items():
        with open(folder / f"{label}.txt", "wb") as output:
            running[label] = subprocess.Popen(command, cwd=folder, stdin=subprocess.DEVNULL, stdout=output,
                stderr=subprocess.STDOUT)

    for label, program in running.items():
        try:
            code = program.wait(max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            failures.append(f"The program for {label} still ran after {LIMIT_SECONDS} seconds.")

            with contextlib.suppress(PermissionError):
                program.kill()
                program.wait()
        else:
            failures += [f"The program for {label} exited with code {code}."] if code else []

    return failures