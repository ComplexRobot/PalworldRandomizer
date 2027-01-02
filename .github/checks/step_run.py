# Runs the steps of system_checks.py and notes what became of them. On a Mac, the steps with a Beside run first, up to
# MOST_BESIDE at once, each as soon as it can, and the other ones follow one after the other, when nothing else runs any
# more. On Windows and Linux every step runs alone, in the order of the list. A step that fails never stops another one
# that does not need it.
import contextlib
import os
import platform
import signal
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from string import Template

from check_step import Step
from check_system import System
from file_kinds import CHECKS
from report import fail, print_error
from step_notes import STEP_OUTPUT, SUMMARY_FILE, Note, write_note
from text_files import ENCODING

BASH = os.environ.get("BASH_PROGRAM", "bash")
SESSION_SCRIPT = f"{CHECKS}/platform-tests/linux_session.sh"

# How many steps run beside each other. A Mac of GitHub has three processors. The publish needs one of them for most of
# its time, and all of them while Cargo links the host.
MOST_BESIDE = 3

# The seconds between two looks at the steps that run beside each other.
LOOK_SECONDS = 0.3

# The minutes after which a step beside others ends that has no limit of its own, so that its output is not lost when
# the whole test runs into its limit.
BESIDE_MINUTES = 30


# A step that runs beside others: its process, the file that takes its output and when it started.
@dataclass(frozen=True)
class _RunningStep:
    step: Step
    process: subprocess.Popen
    output: Path
    started: float

    # The exit code, or None while it runs.
    def exit_code(self) -> int | None:
        return self.process.poll()

    # Ends it with the processes that it started when its time is over, and says so in its output.
    def end_at_limit(self) -> None:
        minutes = self.step.minutes or BESIDE_MINUTES

        if self.exit_code() is None and time.monotonic() - self.started > minutes * 60:
            end_step(self.process)

            with open(self.output, "a", encoding=ENCODING) as output:
                output.write(limit_text(self.step, minutes))


# One run of steps on a system.
class StepRun:
    # Takes the name of the system, the open file for the notes and the folder that RUNNER_TEMP names.
    def __init__(self, system: System, notes, folder: Path) -> None:
        self._system = system
        self._notes = notes
        self._folder = folder

        # The file through which a step hands variables to the later ones, as GITHUB_ENV.
        self._variables = folder / "system-checks-variables.txt"
        self._running: list[_RunningStep] = []
        self._passed: list[str] = []
        self._failed: list[str] = []
        self._left_out: list[str] = []

    # Runs the steps, and returns the names of those that failed.
    def run(self, steps: list[Step]) -> list[str]:
        beside = [step for step in steps if step.beside is not None and self._system == System.MACOS]
        alone = [step for step in steps if step not in beside]
        require_known_names(beside, alone)
        self._run_beside(beside)

        for step in alone:
            self._run_alone(step)

        return self._failed

    # Runs the step alone, unless a step that it needs did not pass. Ends it with the processes that it started when its
    # time is over.
    def _run_alone(self, step: Step) -> None:
        if (step.needs_all and self._failed) or any(name not in self._passed for name in step.needs):
            self._leave_out(step)
            return

        write_note(self._notes, Note.STARTED, step.name)
        print(f"::group::{step.name}", flush=True)
        started = time.monotonic()

        with subprocess.Popen(self._command(step), cwd=step.folder, env=self._environment(step)) as process:
            try:
                exit_code = process.wait(None if step.minutes is None else step.minutes * 60)
            except subprocess.TimeoutExpired:
                end_step(process)
                print(limit_text(step, step.minutes), flush=True)
                exit_code = 1

        self._end(step, exit_code, started)

    # Runs the steps beside each other until each one ended or was left out.
    def _run_beside(self, steps: list[Step]) -> None:
        waiting = sorted(steps, key=lambda step: not step.beside.is_urgent)

        while waiting or self._running:
            self._take_ended()
            waiting = [step for step in waiting if not self._starts_or_falls_out(step)]

            if waiting and not self._running:
                fail(f"These steps wait for each other: {', '.join(step.name for step in waiting)}.")

            time.sleep(LOOK_SECONDS)

    # Ends each step whose time is over. Prints the output of each step that ended and notes its result.
    def _take_ended(self) -> None:
        for each in self._running:
            each.end_at_limit()

        for each in [each for each in self._running if each.exit_code() is not None]:
            self._running.remove(each)
            print(f"::group::{each.step.name}", flush=True)
            print(each.output.read_text(encoding=ENCODING, errors="replace"), flush=True)
            each.output.unlink()
            self._end(each.step, each.exit_code(), each.started)

    # Starts the step when it can start, or leaves it out when it never can. Returns whether it waits no longer.
    def _starts_or_falls_out(self, step: Step) -> bool:
        ended = {*self._passed, *self._failed, *self._left_out}

        if any(name in ended and name not in self._passed for name in step.beside.needs):
            self._leave_out(step)
            return True

        if len(self._running) >= MOST_BESIDE or any(name not in ended for name in step.beside.after) \
            or not self._has_needs(step):
            return False

        self._start(step)
        return True

    # Whether each step that the step needs passed, or runs and has come far enough for its early command.
    def _has_needs(self, step: Step) -> bool:
        missing = {name for name in step.beside.needs if name not in self._passed}
        command = step.beside.early_command
        return not missing or bool(command) and missing <= {each.step.name for each in self._running} \
            and subprocess.run(command, stdout=subprocess.DEVNULL).returncode == 0

    # Starts the step beside the others.
    def _start(self, step: Step) -> None:
        write_note(self._notes, Note.STARTED, step.name)
        print(f"{step.name}: starts beside {len(self._running)} others.", flush=True)
        output = self._folder / STEP_OUTPUT.format(len(self._passed) + len(self._failed) + len(self._running))
        command = [*(["nice"] if step.beside.is_gentle else []), *self._command(step)]

        with open(output, "wb") as file:
            process = subprocess.Popen(command, cwd=step.folder, env=self._environment(step), stdin=subprocess.DEVNULL,
                stdout=file, stderr=subprocess.STDOUT)

        self._running.append(_RunningStep(step, process, output, time.monotonic()))

    # Ends the group of the step's output, and notes and prints its result.
    def _end(self, step: Step, exit_code: int, started: float) -> None:
        print("::endgroup::", flush=True)
        result = Note.FAILED if exit_code else Note.PASSED
        (self._failed if exit_code else self._passed).append(step.name)
        write_note(self._notes, Note.UNAVAILABLE if exit_code and step.is_download else result, step.name)
        print(f"{step.name}: {result.value} after {time.monotonic() - started:.0f} s.", flush=True)

        if exit_code:
            print_error(f"{step.name} failed with exit code {exit_code}.")

    # Says that the step does not run.
    def _leave_out(self, step: Step) -> None:
        self._left_out.append(step.name)
        print(f"{step.name}: left out, because a step before it failed.", flush=True)

    # The command of the step with the variables of the earlier ones, after that of the desktop session when it runs in
    # one.
    def _command(self, step: Step) -> list[str]:
        has_session = step.session is not None and self._system == System.LINUX
        session = [BASH, SESSION_SCRIPT, step.session] if has_session else []
        environment = self._environment(step)
        return [Template(argument).safe_substitute(environment) for argument in (*session, *step.command)]

    # The variables of the step, with those that earlier steps handed over, each on a line of its own. The file for the
    # summary of the run stands in where GitHub gives none, as on the shared Mac.
    def _environment(self, step: Step) -> dict[str, str]:
        lines = self._variables.read_text(encoding=ENCODING).splitlines() if self._variables.exists() else []
        return {"GITHUB_STEP_SUMMARY": str(self._folder / SUMMARY_FILE), **os.environ,
            "GITHUB_ENV": str(self._variables), **dict(line.split("=", 1) for line in lines), **step.environment}


# Fails when a step waits for one that does not run before it, because no result would say that the step was left out.
# The steps beside each other can wait only for each other, and a step alone for all of them and for those before it.
def require_known_names(beside: list[Step], alone: list[Step]) -> None:
    names = [step.name for step in (*beside, *alone)]
    waits = [*((step, (*step.beside.needs, *step.beside.after), names[:len(beside)]) for step in beside),
        *((step, step.needs, names[:place]) for place, step in enumerate(alone, len(beside)))]
    unknown = [f"{step.name} waits for {name}" for step, awaited, known in waits for name in awaited
        if name not in known]

    if unknown:
        fail(f"No such step runs before: {', '.join(unknown)}.")


# What the output says of a step that ran into its limit.
def limit_text(step: Step, minutes: float) -> str:
    return f"{step.name} did not end within {minutes} minutes."


# Ends the process of a step with every one that it started. Kills the process once more by itself, because taskkill can
# fail. That does nothing when the process is gone.
def end_step(process: subprocess.Popen) -> None:
    end_tree(process.pid)
    process.kill()
    process.wait()


# Kills the process with the ID and every one that it started, also those with a group of their own, as the app of the
# host questions has. On macOS and Linux, prints each one that stays because this user may not kill it.
def end_tree(process: int) -> None:
    if platform.system() == System.WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process)])
        return

    children = subprocess.run(["pgrep", "-P", str(process)], capture_output=True, text=True).stdout.split()

    try:
        with contextlib.suppress(ProcessLookupError):
            os.kill(process, signal.SIGKILL)
    except PermissionError:
        print(f"This user may not kill process {process}.", flush=True)

    for child in children:
        end_tree(int(child))
