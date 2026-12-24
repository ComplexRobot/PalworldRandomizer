# Usage: python3 -B test_head.py, in a job with a Mac, with GH_TOKEN, which may only read, and the variables of GitHub
# Actions in the environment.
# Waits for the next head, merges it into its base branch and runs the Mac tests of that checkout, which get neither the
# token nor the files of GitHub Actions. Ends them with every process of their group after TEST_MINUTES, and as soon as
# the coordinator takes the head back. Writes the result to RESULT, and the output with the result above it to the log.
# Sets the outputs name, which no other test has, log, the path of the log, pictures, the folder with the screenshots of
# the failed cases in Safari, mark, that of the result, and those of desktop_base_download.sh. Without a head it sets
# SHARED_MAC_DONE for the rest of the job instead.
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import context
from checkout import Conflict, check_out
from github_hub import DOWNLOAD_SECONDS, GitHubHub
from mark import Mark
from next_head import is_late, wait
from pull_request import PullRequest
from result import write_result
from tests_state import TestsState

LOOK_SECONDS = 180
POLL_SECONDS = 1
RETRY_SECONDS = 60
SPARE_MINUTES = 4

# The minutes of the limit that must be left for the tests that follow the wait for the publication, which take one.
PLATFORM_MINUTES = 5

CHECKS = ".github/checks/system_checks.py"
PUBLICATION = "browser-publication"
BASE_DOWNLOAD = Path(__file__).resolve().parents[1] / "desktop_base_download.sh"

# The start of the names of the variables that a step of GitHub Actions gets and the tests must not see.
HIDDEN = ("ACTIONS_", "GH_", "GITHUB_", "RUNNER_", "SHARED_MAC_")


# The tests ended before their end, with the mark of the result and its description.
class Stopped(Exception):
    # Keeps the mark and the description.
    def __init__(self, mark: Mark, description: str) -> None:
        super().__init__(description)
        self.mark = mark
        self.description = description


# The test of the head of one pull request, whose output goes to the log and to the output of the step.
class HeadTest:
    # Starts the time that the test may take.
    def __init__(self, hub: GitHubHub, pull_request: PullRequest, log: Path) -> None:
        self._hub = hub
        self._pull_request = pull_request
        self._log = log
        self._ends = time.monotonic() + context.TEST_MINUTES * 60
        self._next_look = time.monotonic() + LOOK_SECONDS
        self._steps = context.TEMP / "system-checks.txt"

    # Runs the tests and returns the mark and the description of the result. A failed step counts, whatever stopped the
    # tests after it, unless PyPI did not give the packages. Without one, a fault of GitHub, the network or this
    # computer is no result of the head.
    def run(self) -> tuple[Mark, str]:
        try:
            self._run_all()
            mark, description = Mark.PASSED, "Passed"
        except Stopped as stop:
            mark, description = stop.mark, stop.description
        except Conflict:
            mark = Mark.INCOMPLETE
            description = f"Not tested: conflicts with the newest {self._pull_request.base}. Merge that and push"
        except (subprocess.SubprocessError, OSError) as failure:
            print(f"::warning::{failure}", flush=True)
            mark, description = Mark.LOST, "A command outside the tests failed"

        if self._names("unavailable"):
            return Mark.LOST, "PyPI did not give the packages of the tests"

        failed = self._names("failed")

        if failed and mark is not Mark.FAILED:
            return Mark.FAILED, f"Failed: {', '.join(failed)}"

        return mark, description

    # Checks the head out and runs both parts of its tests.
    def _run_all(self) -> None:
        check_out(self._pull_request.head, self._pull_request.base, context.CHECKOUT)

        if not (context.CHECKOUT / CHECKS).exists():
            raise Stopped(Mark.INCOMPLETE, f"Not tested: {CHECKS} is missing. Merge the newest default branch")

        context.TEMP.mkdir()
        # The tests build the app of the base commit when this does not give it.
        subprocess.run(["bash", str(BASE_DOWNLOAD), ".build/base-app"], cwd=context.CHECKOUT, timeout=DOWNLOAD_SECONDS)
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
            raise Stopped(Mark.FAILED, f"Failed: {CHECKS} {part} ended with exit code {process.returncode}")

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
            raise Stopped(Mark.FAILED, f"Failed: {step} ran into the limit of {context.TEST_MINUTES:g} minutes")

    # Looks every LOOK_SECONDS at the pull request, and raises Stopped when this Mac no longer has its head. A look that
    # fails says nothing.
    def _check_need(self) -> None:
        if time.monotonic() < self._next_look:
            return

        self._next_look = time.monotonic() + LOOK_SECONDS

        mine = self._pull_request

        try:
            found = next((each for each in self._hub.pull_requests() if each.status == mine.status
                and each.test_name == mine.test_name), None)
        except subprocess.SubprocessError as failure:
            print(f"::warning::GitHub did not answer during the test: {failure}", flush=True)
            return

        if found is None:
            raise Stopped(Mark.LOST, "The coordinator took the head back")

        self._pull_request = found

    # Downloads the browser publication of the head's Tests run into the checkout. Waits for it while that run goes on
    # and no test of the head failed, on this Mac or in that run. When the wait or the download leaves less than
    # PLATFORM_MINUTES, the head gets no result, because the tests that follow would run into its limit without a fault
    # of its own. A head whose own tests left less gets one try.
    def _download_publication(self) -> None:
        run = self._pull_request.tests_run
        last = max(self._ends - PLATFORM_MINUTES * 60, time.monotonic() + RETRY_SECONDS)

        while True:
            has_ended = self._hub.has_ended(run)
            is_there = self._hub.artifact(run, PUBLICATION) is not None

            if is_there:
                self._hub.download(run, PUBLICATION, context.CHECKOUT / ".publish" / "Browser")
            elif has_ended:
                raise Stopped(Mark.INCOMPLETE,
                    f"Not tested: the Tests run holds no artifact {PUBLICATION}. Run all of its jobs again")
            elif self._names("failed") or self._pull_request.tests is TestsState.RED:
                raise Stopped(Mark.LOST, "A test failed before the browser publication of the Tests run came")

            if time.monotonic() > last:
                raise Stopped(Mark.LOST, "The browser publication of the Tests run did not come in time")

            if is_there:
                return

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


# Hands the value with the name to the later steps, through the file that the variable of GitHub Actions names.
def hand_over(variable: str, name: str, value: object) -> None:
    with open(os.environ[variable], "a", encoding="utf-8") as file:
        file.write(f"{name}={value}\n")


# Tests the next head, if any. An alarm ends this process when a call outside the tests hangs, and leaves the result
# that stands in RESULT from the start.
def main() -> None:
    hub = GitHubHub(os.environ["GITHUB_REPOSITORY"])
    tested = context.TESTED.read_text(encoding="utf-8")
    pull_request = wait(hub, int(os.environ["GITHUB_RUN_ID"]), tested, context.WAIT_MINUTES * 60)

    if pull_request is None:
        hand_over("GITHUB_ENV", "SHARED_MAC_DONE", "yes")
        return

    name = pull_request.test_name
    title = f"#{pull_request.number} at {pull_request.head}"
    print(f"This Mac tests {title}.", flush=True)
    context.TESTED.write_text(name, encoding="utf-8")
    context.RESULT.write_text(write_result(Mark.LOST, "The script that runs the tests ended early", False))
    log = context.FOLDER / f"checks-macOS-{name}.txt"
    log.touch()
    hand_over("GITHUB_OUTPUT", "name", name)
    hand_over("GITHUB_OUTPUT", "log", log)
    hand_over("GITHUB_OUTPUT", "pictures", context.TEMP / "case-screenshots")
    signal.alarm(int((context.TEST_MINUTES + SPARE_MINUTES) * 60))
    mark, description = HeadTest(hub, pull_request, log).run()
    context.RESULT.write_text(write_result(mark, description, is_late()))
    hand_over("GITHUB_OUTPUT", "mark", mark.value)
    summary = f"Checks on macOS of {title}\n{mark.value}: {description}\n\n"
    log.write_bytes(summary.encode() + log.read_bytes())
    print(summary)


if __name__ == "__main__":
    main()