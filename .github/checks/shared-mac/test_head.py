# Usage: python3 -B test_head.py, in a job with a Mac, with GH_TOKEN, which may only read, and the variables of GitHub
# Actions in the environment.
# Waits for the next head, merges it into its base branch and runs the Mac tests of that checkout, which get neither the
# token nor the files of GitHub Actions. The shared cases in Safari come from a second checkout, that of the merge from
# which the Tests run built the browser app, so that no later change of the base branch counts there. Ends the tests
# with every process of their group after TEST_MINUTES, and as soon as the coordinator takes the head back. Writes the
# result to RESULT, and the output with the result above it to the log. Without a head it leaves out the rest of the
# job. Otherwise it sets the outputs of desktop_crates.sh, those of base_app_download.sh and these:
#   name            the name of the test, which no other test has
#   log             the file with the output
#   result          the file with the result
#   result-name     the name of the artifact for the result
#   checkout        the folder with the tested files
#   screenshots     the folder with the screenshots of the failed cases in Safari
#   app-state       the folder with the state of the desktop app at the first failed test
#   app-folder      the folder with the app that the tests built
#   base-folder     the folder with the app of the base commit
#   crates-folder   the folder with the crates that stay on this Mac
#   mark            the mark of the result
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import folders
import publication
from artifacts import PUBLICATION, log_name, result_name
from checkout import Conflict, ForeignCommit, check_out, check_out_tested
from checks import (APP_STATE, BASE_APP, BROWSER_CHECKOUT, CHECKS_FOLDER, ENCODING, NOTES_FILE, SCREENSHOTS_FOLDER,
    Note, noted_steps, print_warning)
from commands import FAULTS
from github_hub import DOWNLOAD_SECONDS, GitHubHub
from handover import end_work, set_output
from limits import PUBLICATION_MINUTES, SPARE_MINUTES, TEST_MINUTES, WAIT_MINUTES
from mac_hub import MacHub
from mark import Mark
from next_head import is_late, wait
from pull_request import PullRequest
from result import SCRIPT_ENDED, write_result
from stopped import Stopped

LOOK_SECONDS = 180
POLL_SECONDS = 1

SCRIPT = ".github/checks/system_checks.py"
APP_FOLDER = ".publish/macOS"
PUBLICATION_FOLDER = ".publish/Browser"
SCRIPTS_FOLDER = ".build/Release/PalworldRandomizer.DomRenderer/obj/scripts"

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
        self._browser_checkout = folders.CHECKOUT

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

    # Checks the head out and runs both parts of its tests.
    def _run_all(self) -> None:
        merge = check_out(self._pull_request.head, self._pull_request.base, folders.CHECKOUT)
        self._tell(f"The desktop app comes from this commit: {merge}.")

        if not (folders.CHECKOUT / SCRIPT).exists():
            raise Stopped(Mark.INCOMPLETE, f"Not tested: {SCRIPT} is missing. Merge the newest default branch")

        folders.TEMP.mkdir()

        # The tests compile the crates and build the app of the base commit when these do not give them.
        for script, *arguments in (("desktop_crates.sh", "download", str(folders.CRATES)),
            ("base_app_download.sh", "desktop-app", BASE_APP)):
            subprocess.run(["bash", str(CHECKS_FOLDER / script), *arguments], cwd=folders.CHECKOUT,
                timeout=DOWNLOAD_SECONDS)

        self._run_checks("desktop")
        self._fetch_publication(merge)
        self._run_checks("platform")

    # Gets the browser publication into the checkout with the cases for it, which is the one of the merge unless the
    # Tests run names another commit. The time that this takes depends on another run, so it does not count toward the
    # limit of the head.
    def _fetch_publication(self, merge: str) -> None:
        started = time.monotonic()
        run = publication.wait(self._hub, self._look, lambda: bool(steps_with(Note.FAILED)))

        with TemporaryDirectory() as scripts:
            commit = publication.fetch_scripts(self._hub, run, Path(scripts))

            if commit is not None:
                merge = self._check_out_tested(commit)
                shutil.copytree(scripts, folders.APP_CHECKOUT / SCRIPTS_FOLDER)
                self._browser_checkout = folders.APP_CHECKOUT

        self._hub.download(run, PUBLICATION, self._browser_checkout / PUBLICATION_FOLDER)
        named = f"the merge into {commit}" if commit is not None else "a commit that it does not name"
        self._tell(f"Tests run {run} built the browser app from {named}.")
        self._tell(f"The shared cases in Safari come from this commit: {merge}.")
        self._ends += time.monotonic() - started

    # Checks out the merge into the commit that the Tests run names, and returns its subject and its parents. The name
    # is untrusted text, which the description of the result shows in quotes and without line breaks.
    def _check_out_tested(self, commit: str) -> str:
        pull_request = self._pull_request

        try:
            return check_out_tested(pull_request.head, pull_request.base, commit, folders.APP_CHECKOUT)
        except ForeignCommit as failure:
            raise Stopped(Mark.INCOMPLETE, "Not tested: the commit that the Tests run names for its app is not in "
                f"{pull_request.base}: {commit!r}") from failure

    # Adds the text to the log and to the output of the step.
    def _tell(self, text: str) -> None:
        print(text, flush=True)

        with open(self._log, "a", encoding=ENCODING) as log:
            print(text, file=log)

    # Runs the part of the checks and waits for its end. Fails when it ends with an error that no step explains.
    def _run_checks(self, part: str) -> None:
        command = [sys.executable, "-B", SCRIPT, "macOS", part]

        with open(self._log, "ab") as output:
            process = subprocess.Popen(command, cwd=folders.CHECKOUT, env=environment(self._browser_checkout),
                stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)

        try:
            self._wait(process)
        finally:
            end_group(process)

        if process.returncode and not steps_with(Note.FAILED):
            raise Stopped(Mark.FAILED, f"Failed: {SCRIPT} {part} ended with exit code {process.returncode}")

    # Copies the output to the step while the process runs. Raises Stopped when the time is over or the head was taken
    # back.
    def _wait(self, process: subprocess.Popen) -> None:
        with open(self._log, "rb") as output:
            output.seek(0, os.SEEK_END)

            while process.poll() is None:
                self._check_time()
                self._look()
                time.sleep(POLL_SECONDS)
                copy(output)

            copy(output)

    # Raises Stopped when the time of the head is over, and names the step that ran.
    def _check_time(self) -> None:
        if time.monotonic() > self._ends:
            step = (steps_with(Note.STARTED) or ["The checkout"])[-1]
            raise Stopped(Mark.FAILED, f"Failed: {step} ran into the limit of {TEST_MINUTES:g} minutes")

    # The pull request as GitHub showed it at most LOOK_SECONDS ago. Raises Stopped when this Mac no longer has its
    # head. A look that fails says nothing.
    def _look(self) -> PullRequest:
        if time.monotonic() < self._next_look:
            return self._pull_request

        self._next_look = time.monotonic() + LOOK_SECONDS
        mine = self._pull_request

        try:
            now = next((each for each in self._hub.pull_requests() if each.status == mine.status
                and each.test_name == mine.test_name), None)
        except subprocess.SubprocessError as failure:
            print_warning(f"GitHub did not answer during the test: {failure}")
            return mine

        if now is None:
            raise Stopped(Mark.LOST, "The coordinator took the head back")

        self._pull_request = now
        return now


# The names of the steps on which system_checks.py made the note.
def steps_with(note: Note) -> list[str]:
    return noted_steps(folders.TEMP / NOTES_FILE, note)


# The environment of the tests: that of the job without HIDDEN, with files and folders of their own in the place of
# those of the job, and the checkout with the browser publication.
def environment(browser_checkout: Path) -> dict[str, str]:
    kept = {name: value for name, value in os.environ.items() if not name.startswith(HIDDEN)}
    return {**kept, "GITHUB_ACTIONS": "true", "GITHUB_WORKSPACE": str(folders.CHECKOUT), "RUNNER_OS": "macOS",
        "RUNNER_TEMP": str(folders.TEMP), "PYTHONUTF8": "1", BROWSER_CHECKOUT: str(browser_checkout)}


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
        ("checkout", folders.CHECKOUT), ("screenshots", folders.TEMP / SCREENSHOTS_FOLDER),
        ("app-state", folders.CHECKOUT / APP_STATE),
        ("app-folder", folders.CHECKOUT / APP_FOLDER), ("base-folder", folders.CHECKOUT / BASE_APP),
        ("crates-folder", folders.CRATES)):
        set_output(output, value)

    signal.alarm((TEST_MINUTES + PUBLICATION_MINUTES + SPARE_MINUTES) * 60)
    mark, description = HeadTest(hub, pull_request, log).run()
    folders.RESULT.write_text(write_result(mark, description, is_late()), encoding=ENCODING)
    set_output("mark", mark.value)
    summary = f"Checks on macOS of {title}\n{mark.value}: {description}\n\n"
    log.write_bytes(summary.encode() + log.read_bytes())
    print(summary, flush=True)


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