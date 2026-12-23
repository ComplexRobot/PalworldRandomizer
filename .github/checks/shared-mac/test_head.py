# Usage: python3 -B test_head.py <log file>, in a job with a Mac after wait_task.py, with GH_TOKEN, which may only read,
# and the variables of GitHub Actions in the environment. Merges the head in TASK into its base branch and runs the Mac
# tests of that checkout, which get neither the token nor the files of GitHub Actions. Ends them with every process of
# their group after TEST_MINUTES, and as soon as the Linux side takes the head back. Writes the result to RESULT, and
# the output with the result above it to the log file.
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import context
import crates
from checkout import Conflict, check_out
from github_hub import GitHubHub
from kind import Kind
from task import Task

LOOK_SECONDS = 60
POLL_SECONDS = 1
RETRY_SECONDS = 60
SPARE_MINUTES = 4
CHECKS = ".github/checks/system_checks.py"
PUBLICATION = "browser-publication"

# The start of the names of the variables that a step of GitHub Actions gets and the tests must not see.
HIDDEN = ("ACTIONS_", "GH_", "GITHUB_", "RUNNER_", "SHARED_MAC_")


# The tests ended before their end, with the kind of the result and its description.
class Stopped(Exception):
    def __init__(self, kind: Kind, description: str) -> None:
        super().__init__(description)
        self.kind = kind
        self.description = description


# The test of one head, whose output goes to the log file and to the output of the step.
class HeadTest:
    def __init__(self, hub: GitHubHub, task: Task, log: Path) -> None:
        self._hub = hub
        self._task = task
        self._log = log
        self._ends = time.monotonic() + context.TEST_MINUTES * 60
        self._next_look = time.monotonic() + LOOK_SECONDS
        self._steps = context.TEMP / "system-checks.txt"

    # Runs the tests and returns the kind and the description of the result. A failed step counts, whatever stopped the
    # tests after it. Without one, a fault of GitHub, the network or this computer is no result of the head.
    def run(self) -> tuple[Kind, str]:
        started = time.monotonic()

        try:
            self._run_all()
            kind, description = Kind.PASSED, f"Passed after {(time.monotonic() - started) / 60:.0f} min"
        except Stopped as stop:
            kind, description = stop.kind, stop.description
        except Conflict:
            kind = Kind.INCOMPLETE
            description = f"Not tested: conflicts with the newest {self._task.entry.base}. Merge that and push"
        except (subprocess.SubprocessError, OSError) as failure:
            print(f"::warning::{failure}", flush=True)
            kind, description = Kind.FAULT, "A command outside the tests failed"

        failed = self._names("failed")

        if failed and kind is not Kind.FAILED:
            return Kind.FAILED, f"Failed: {', '.join(failed)}"

        return kind, description

    # Checks the head out and runs both parts of its tests.
    def _run_all(self) -> None:
        check_out(self._task.head, self._task.entry.base, context.CHECKOUT)

        if not (context.CHECKOUT / CHECKS).exists():
            raise Stopped(Kind.INCOMPLETE, f"Not tested: {CHECKS} is missing. Merge the newest default branch")

        context.TEMP.mkdir()
        if (context.CHECKOUT / "trial-hang.txt").exists():
            context.TEST_MINUTES = 3
            self._ends = time.monotonic() + 180
        crates.bring(context.CHECKOUT, context.CRATES)
        self._run_checks("desktop")
        self._download_publication()
        self._run_checks("platform")

    # The names of the steps that system_checks.py noted with the word.
    def _names(self, word: str) -> list[str]:
        lines = self._steps.read_text(encoding="utf-8").splitlines() if self._steps.exists() else []
        return [name for noted, name in (line.split("\t") for line in lines) if noted == word]

    # Runs the part of the checks and waits for its end. Fails when it ends with an error that no step explains.
    def _run_checks(self, part: str) -> None:
        command = [sys.executable, "-B", CHECKS, "macOS", part]

        with open(self._log, "ab") as output:
            process = subprocess.Popen(command, cwd=context.CHECKOUT, env=self._environment(), stdin=subprocess.DEVNULL,
                stdout=output, stderr=subprocess.STDOUT, start_new_session=True)

        try:
            self._wait(process)
        finally:
            end_group(process)

        if process.returncode and not self._names("failed"):
            raise Stopped(Kind.FAILED, f"Failed: {CHECKS} {part} ended with exit code {process.returncode}")

    # Copies the output to the step while the process runs. Raises Stopped when the time is over or the head was taken
    # back.
    def _wait(self, process: subprocess.Popen) -> None:
        with open(self._log, "rb") as output:
            output.seek(0, os.SEEK_END)

            while process.poll() is None:
                self._check_time()
                self._check_need()
                time.sleep(POLL_SECONDS)
                copy(output)

            copy(output)

    # Raises Stopped when the time of the head is over, and names the step that ran.
    def _check_time(self) -> None:
        if time.monotonic() > self._ends:
            step = (self._names("started") or ["The checkout"])[-1]
            raise Stopped(Kind.FAILED, f"Failed: {step} ran into the limit of {context.TEST_MINUTES} minutes")

    # Looks every LOOK_SECONDS whether this job still has the head, and raises Stopped when it does not. A look that
    # fails says nothing.
    def _check_need(self) -> None:
        if time.monotonic() < self._next_look:
            return

        try:
            is_current = self._task.is_current(self._hub.logs())
        except subprocess.SubprocessError as failure:
            print(f"::warning::The logs could not be read during the test: {failure}", flush=True)
            is_current = True

        self._next_look = time.monotonic() + LOOK_SECONDS

        if not is_current:
            raise Stopped(Kind.FAULT, "The Linux side took the head back")

    # Downloads the browser publication of the head's Tests run into the checkout. Waits for it while that run goes on,
    # and ends at once when the run ended without it.
    def _download_publication(self) -> None:
        run = self._task.entry.tests_run

        while True:
            has_ended = self._hub.has_ended(run)

            if self._hub.artifact(run, PUBLICATION) is not None:
                self._hub.download(run, PUBLICATION, context.CHECKOUT / ".publish" / "Browser")
                return

            if has_ended:
                raise Stopped(Kind.INCOMPLETE,
                    f"Not tested: the Tests run holds no artifact {PUBLICATION}. Run all of its jobs again")

            if time.monotonic() > self._ends:
                raise Stopped(Kind.FAULT, "The Tests run did not upload the browser publication in time")

            self._check_need()
            time.sleep(RETRY_SECONDS)

    # The environment of the tests: that of the job without what GitHub Actions adds, with files and folders of their
    # own in the place of those of the job.
    def _environment(self) -> dict[str, str]:
        kept = {name: value for name, value in os.environ.items() if not name.startswith(HIDDEN)}
        return {**kept, "GITHUB_ACTIONS": "true", "GITHUB_WORKSPACE": str(context.CHECKOUT), "RUNNER_OS": "macOS",
            "RUNNER_TEMP": str(context.TEMP), "PYTHONUTF8": "1"}


# Prints what the output holds past the place up to which it was read.
def copy(output) -> None:
    sys.stdout.buffer.write(output.read())
    sys.stdout.flush()


# Kills every process in the group of the process, and waits for the process.
def end_group(process: subprocess.Popen) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        print("No process of the tests is left in their group.", flush=True)

    process.wait()


# Writes the result.
def write_result(kind: Kind, description: str) -> None:
    context.RESULT.write_text(json.dumps({"kind": kind.value, "description": description}), encoding="utf-8")


# Tests the head in TASK and writes the result. An alarm ends this process when a call outside the tests hangs, and
# leaves the fault that stands in RESULT from the start.
def main(log: Path) -> None:
    write_result(Kind.FAULT, "The script that runs the tests on the Mac ended early")
    log.touch()
    signal.alarm((context.TEST_MINUTES + SPARE_MINUTES) * 60)
    task = Task.load(context.TASK)
    kind, description = HeadTest(context.hub(), task, log).run()
    write_result(kind, description)
    summary = f"Checks on macOS of #{task.entry.number} at {task.head}\n{description}\n\n"
    log.write_bytes(summary.encode() + log.read_bytes())
    print(summary)


if __name__ == "__main__":
    main(Path(sys.argv[1]))