# The cases of the commits from which the desktop app and the shared cases in Safari come. A repo on Linux stands for
# the one on GitHub, and its base branch gets a newer shared case after the build of the browser app.
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import checkout
import folders
import test_head
from artifacts import BASE_COMMIT, PUBLICATION
from checks import BROWSER_CHECKOUT
from git import git
from mark import Mark
from pull_request import PullRequest
from status import Status
from tests_state import TestsState

URL = "https://github.com/owner/repo.git"
CASES = "cases.txt"

# A checkout's system_checks.py that prints its part, the shared cases of the checkout which that part tests, and the
# files that no commit holds there.
PRINTING = f"""
import os, subprocess, sys
folder = os.environ["{BROWSER_CHECKOUT}"] if sys.argv[2] == "platform" else "."
print(sys.argv[2], open(os.path.join(folder, "{CASES}")).read(), flush=True)
subprocess.run(["git", "ls-files", "--others"], cwd=folder)
"""


# Puts what a Tests run uploads under the name into the folder, with the commit that it names, or none for None.
def upload(name: str, folder: Path, commit: str | None) -> None:
    files = {"app": ""} if name == PUBLICATION else {"script": "", BASE_COMMIT: commit}
    folder.mkdir(parents=True, exist_ok=True)

    for file, text in files.items():
        if text is not None:
            (folder / file).write_text(text)


# The test of a head by test_head.py after a newer case landed.
class BrowserCheckoutCases(unittest.TestCase):
    # Makes the repo with the commit of the app, the newest one of the base branch and the head.
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        git(self.repo, "init", "--quiet", "--initial-branch=main")
        (self.repo / test_head.SCRIPT).parent.mkdir(parents=True)
        (self.repo / test_head.SCRIPT).write_text(PRINTING)
        self.old = self.commit(CASES, "old")
        git(self.repo, "checkout", "--quiet", "-b", "head")
        self.head = self.commit("head.txt", "head")
        git(self.repo, "checkout", "--quiet", "main")
        self.commit(CASES, "old new")

    # Commits all files after it wrote the text to the path, and returns the commit.
    def commit(self, path: str, text: str) -> str:
        (self.repo / path).write_text(text)
        git(self.repo, "add", ".")
        git(self.repo, *checkout.AUTHOR, "commit", "--quiet", "-m", "text")
        return git(self.repo, "rev-parse", "HEAD")

    # Tests the head with the app of Tests run 7, which names the commit, with the repo in the place of the one on
    # GitHub. Returns the mark, the description and the lines of the log.
    def result(self, commit: str | None) -> tuple[Mark, str, list[str]]:
        settings = {"GITHUB_REPOSITORY": "owner/repo", "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_VALUE_0": URL,
            "GIT_CONFIG_KEY_0": f"url.{self.repo}.insteadOf"}
        hub = mock.Mock(download=lambda _, name, folder: upload(name, folder, commit))

        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            places = {place: folder / place for place in ("CHECKOUT", "APP_CHECKOUT", "TEMP", "CRATES")}

            with (mock.patch.dict(os.environ, settings), mock.patch.multiple(folders, **places),
                mock.patch.multiple(test_head, CHECKS_FOLDER=folder, copy=mock.DEFAULT)):
                mark, description = test_head.HeadTest(hub, PullRequest(1, self.head, "main", 7, TestsState.GREEN, 0,
                    Status()), folder / "log.txt").run()

            return mark, description, (folder / "log.txt").read_text().splitlines()

    # The run names the older commit. Safari gets its cases, with the app and the scripts of the run beside them.
    def test_the_cases_in_safari_come_from_the_commit_of_the_app(self) -> None:
        mark, _, log = self.result(f"{self.old}\n")
        self.assertIs(Mark.PASSED, mark)
        self.assertEqual(["platform old", *(f"{test_head.SCRIPTS_FOLDER}/{name}" for name in (BASE_COMMIT, "script")),
            f"{test_head.PUBLICATION_FOLDER}/app"], log[-4:])

    # The desktop part still tests the newest commit of the base branch.
    def test_the_desktop_app_comes_from_the_newest_commit(self) -> None:
        self.assertIn("desktop old new", self.result(self.old)[2])

    # A run that began before tests.yml named the commit gets the cases of the newest one.
    def test_a_run_that_names_no_commit_gets_the_newest_cases(self) -> None:
        mark, _, log = self.result(None)
        self.assertIs(Mark.PASSED, mark)
        self.assertEqual(["platform old new", f"{test_head.PUBLICATION_FOLDER}/app"], log[-2:])

    # The head itself, an unknown commit, a branch, an option of git and an empty text are no commits of the base
    # branch. The description says so, and no case runs in Safari.
    def test_a_commit_outside_the_base_branch_is_refused(self) -> None:
        for commit in (self.head, "0" * 40, "main", "--all", ""):
            with self.subTest(commit=commit):
                mark, description, log = self.result(commit)
                self.assertEqual((Mark.INCOMPLETE, "Not tested: the commit that the Tests run names for its app is not "
                    f"in main: {commit!r}"), (mark, description))
                self.assertEqual("desktop old new", log[-1])

    # The log names the commit of the browser app and the one of the cases.
    def test_the_log_names_the_commits_of_the_app_and_of_the_cases(self) -> None:
        log = self.result(self.old)[2]
        self.assertIn(f"Tests run 7 built the browser app from the merge into {self.old}.", log)
        self.assertIn(f"The shared cases in Safari come from this commit: Merge {self.head} into {self.old}, parents "
            f"{self.old} {self.head}.", log)


if __name__ == "__main__":
    unittest.main()