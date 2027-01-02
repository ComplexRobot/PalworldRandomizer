# Usage: python3 -B test_head.py, in a job with a Mac, with GH_TOKEN, which may only read, and the variables of GitHub
# Actions in the environment.
# Waits for the next head, merges it into its base branch and runs the Mac tests of that checkout, which get neither the
# token nor the files of GitHub Actions. Ends the tests with every process of their group after TEST_MINUTES, and as
# soon as the coordinator takes the head back. Writes the result to RESULT. Writes to the log the result, the summary of
# the tests, which names each check that failed or needed a retry, and the output. Without a head it leaves out the rest
# of the job. Otherwise it sets the outputs of desktop_crates.sh and those of base_app_download.sh, unless these were
# broken off, and the following ones:
#   name            the name of the test, which no other test has
#   log             the file with the output
#   result          the file with the result
#   result-name     the name of the artifact for the result
#   checkout        the folder with the tested files
#   app-state       the folder with the state of the desktop app at the first failed try of a check
#   app-folder      the folder with the app that the tests built
#   base-folder     the folder with the app of the base commit
#   crates-folder   the folder with the crates that stay on this Mac
#   mark            the mark of the result
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import folders
from artifacts import log_name, result_name
from checkout import Conflict, check_out
from checks import APP_STATE, BASE_APP, DOWNLOADS_END, ENCODING, NOTES_FILE, STEP_OUTPUT, SUMMARY_FILE, \
    Note, Part, System, noted_steps, print_warning, running_steps
from commands import FAULTS
from downloads import Downloads, end_path
from github_hub import GitHubHub
from handover import end_work, set_output
from limits import SPARE_MINUTES, TEST_MINUTES, WAIT_MINUTES
from mac_hub import MacHub
from mark import Mark
from next_head import is_late, wait
from process_group import end_group
from pull_request import PullRequest
from result import SCRIPT_ENDED, write_result
from stopped import Stopped

LOOK_SECONDS = 180
POLL_SECONDS = 1

SCRIPT = ".github/checks/system_checks.py"
APP_FOLDER = ".publish/macOS"

# The start of the names of the variables that a step of GitHub Actions gets and the tests must not see.
HIDDEN = ("ACTIONS_", "GH_", "GITHUB_", "RUNNER_", "SHARED_MAC_")


# The test of the head of one pull request, whose output goes to the log and to the output of the step.
class HeadTest:
    # Starts the time that the test may take.
    def __init__(self, hub: MacHub, pull_request: PullRequest, log: Path) -> None:
        self._hub = hub
        self._pull_request = pull_request
        self._log = log
        self._ends = time.monotonic() + TEST_MINUTES * 60
        self._next_look = time.monotonic() + LOOK_SECONDS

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
        except FAULTS as failure:
            print_warning(str(failure))
            mark, description = Mark.LOST, "A command outside the tests failed"

        if steps_with(Note.UNAVAILABLE):
            return Mark.LOST, "PyPI did not give the packages of the tests"

        failed = steps_with(Note.FAILED)

        if failed and mark is not Mark.FAILED:
            return Mark.FAILED, f"Failed: {', '.join(failed)}"

        return mark, description

    # Checks the head out and runs both parts of its tests, beside the first of which the downloads run.
    def _run_all(self) -> None:
        merge = check_out(self._pull_request.head, self._pull_request.base, folders.CHECKOUT)
        text = f"The tested files come from this commit: {merge}."
        print(text, flush=True)
        self._log.write_text(f"{text}\n", encoding=ENCODING)

        if not (folders.CHECKOUT / SCRIPT).exists():
            raise Stopped(Mark.INCOMPLETE, f"Not tested: {SCRIPT} is missing. Merge the newest default branch")

        folders.TEMP.mkdir()
        downloads = Downloads()

        try:
            self._run_checks(Part.DESKTOP, downloads)
            self._run_checks(Part.PLATFORM, downloads)
            downloads.wait()
        finally:
            downloads.end()

    # Runs the part of the checks and waits for its end. Fails when it ends with an error that no step explains.
    def _run_checks(self, part: Part, downloads: Downloads) -> None:
        command = [sys.executable, "-B", SCRIPT, System.MACOS, part]

        with open(self._log, "ab") as output:
            process = subprocess.Popen(command, cwd=folders.CHECKOUT, env=environment(),
                stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)

        try:
            self._wait(process, downloads)
        finally:
            end_group(process)
            self._keep_output()

        if process.returncode and not steps_with(Note.FAILED):
            raise Stopped(Mark.FAILED, f"Failed: {SCRIPT} {part} ended with exit code {process.returncode}")

    # Adds the output of the steps beside others that had no end to the log.
    def _keep_output(self) -> None:
        with open(self._log, "ab") as log:
            for output in sorted(folders.TEMP.glob(STEP_OUTPUT.format("*"))):
                log.write(output.read_bytes())

    # Copies the output to the step while the process runs. Raises Stopped when the time of the head or that of the
    # downloads is over or the head was taken back.
    def _wait(self, process: subprocess.Popen, downloads: Downloads) -> None:
        with open(self._log, "rb") as output:
            output.seek(0, os.SEEK_END)

            while process.poll() is None:
                self._check_time()
                downloads.check_time()
                self._look()
                time.sleep(POLL_SECONDS)
                copy(output)

            copy(output)

    # Raises Stopped when the time of the head is over, and names the steps that ran.
    def _check_time(self) -> None:
        if time.monotonic() > self._ends:
            steps = ", ".join(running_steps(folders.TEMP / NOTES_FILE)) or "The checkout"
            raise Stopped(Mark.FAILED, f"Failed: {steps} ran into the limit of {TEST_MINUTES:g} minutes")

    # Asks GitHub every LOOK_SECONDS whether this Mac still has its head, and raises Stopped when it does not. A look
    # that fails says nothing.
    def _look(self) -> None:
        if time.monotonic() < self._next_look:
            return

        self._next_look = time.monotonic() + LOOK_SECONDS
        mine = self._pull_request

        try:
            has_head = any(each.status == mine.status and each.test_name == mine.test_name
                for each in self._hub.pull_requests())
        except subprocess.SubprocessError as failure:
            print_warning(f"GitHub did not answer during the test: {failure}")
            return

        if not has_head:
            raise Stopped(Mark.LOST, "The coordinator took the head back")


# The names of the steps on which system_checks.py made the note.
def steps_with(note: Note) -> list[str]:
    return noted_steps(folders.TEMP / NOTES_FILE, note)


# The environment of the tests: that of the job without HIDDEN, with files and folders of their own in the place of
# those of the job.
def environment() -> dict[str, str]:
    kept = {name: value for name, value in os.environ.items() if not name.startswith(HIDDEN)}
    return {**kept, "GITHUB_ACTIONS": "true", "GITHUB_WORKSPACE": str(folders.CHECKOUT), "RUNNER_OS": System.MACOS,
        "RUNNER_TEMP": str(folders.TEMP), "PYTHONUTF8": "1", DOWNLOADS_END: str(end_path())}


# The start of the log of the test with the title: its result, and what the tests wrote into their summary.
def log_start(title: str, mark: Mark, description: str) -> str:
    summary = folders.TEMP / SUMMARY_FILE
    told = summary.read_text(encoding=ENCODING, errors="replace") if summary.exists() else ""
    return f"Checks on macOS of {title}\n{mark.value}: {description}\n\n{told}"


# Prints what the output holds past the place up to which it was read.
def copy(output) -> None:
    sys.stdout.buffer.write(output.read())
    sys.stdout.flush()


# Tests the head of the pull request, and hands the result to the later steps. An alarm ends this process when a call
# outside the tests hangs, and leaves the result that stands in RESULT from the start.
def test(hub: MacHub, pull_request: PullRequest) -> None:
    name = pull_request.test_name
    title = f"#{pull_request.number} at {pull_request.head}"
    print(f"This Mac tests {title}.", flush=True)
    folders.LAST_TEST.write_text(name, encoding=ENCODING)
    folders.RESULT.write_text(write_result(Mark.LOST, SCRIPT_ENDED, False), encoding=ENCODING)
    log = folders.FOLDER / log_name(name)
    log.touch()

    for output, value in (("name", name), ("log", log), ("result", folders.RESULT), ("result-name", result_name(name)),
        ("checkout", folders.CHECKOUT), ("app-state", folders.CHECKOUT / APP_STATE),
        ("app-folder", folders.CHECKOUT / APP_FOLDER), ("base-folder", folders.CHECKOUT / BASE_APP),
        ("crates-folder", folders.CRATES)):
        set_output(output, value)

    signal.alarm((TEST_MINUTES + SPARE_MINUTES) * 60)
    mark, description = HeadTest(hub, pull_request, log).run()
    folders.RESULT.write_text(write_result(mark, description, is_late()), encoding=ENCODING)
    set_output("mark", mark.value)
    start = log_start(title, mark, description)
    log.write_bytes(start.encode() + log.read_bytes())
    print(start, flush=True)


# Waits for the next head, and tests it if one comes.
def main() -> None:
    hub = GitHubHub(os.environ["GITHUB_REPOSITORY"])
    last_test = folders.LAST_TEST.read_text(encoding=ENCODING)
    pull_request = wait(hub, int(os.environ["GITHUB_RUN_ID"]), last_test, WAIT_MINUTES * 60)

    if pull_request is None:
        end_work()
    else:
        test(hub, pull_request)


if __name__ == "__main__":
    main()