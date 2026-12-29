# Usage: python -B .github/checks/test_groups_cases.py, in a job of GitHub, in a checkout.
# Tests of test_groups.py in small repos of their own, and of the entries that the checkout has for its files.
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import test_groups
from git_command import git
from test_groups import DATA, NONE, TESTS, changes, is_used, read_entries, used_changes
from text_files import ENCODING

SCRIPT = test_groups.__file__
AUTHOR = ("-c", "user.name=Cases", "-c", "user.email=cases@localhost")
SMALL_DATA = f"""# Three headings.
[browser desktop mac]
App/
{DATA}

[browser]
browser_*

[{NONE}]
App/*.md
README.md
"""
FILES = {DATA: SMALL_DATA, "App/Page.ts": "1", "App/Notes.md": "2", "browser_page.py": "3", "README.md": "4"}
# Texts of DATA that cannot be read, each with what the message about it names: a heading that stands twice, an entry
# that does, a heading with an unknown group, an indented entry and an entry without a heading.
UNREADABLE = {
    f"{SMALL_DATA}\n[browser]\nNew.py\n": "'browser'",
    f"{SMALL_DATA}README.md\n": "'README.md'",
    SMALL_DATA.replace("[browser]", "[browsers]"): "[browsers]",
    f"{SMALL_DATA}  New.py\n": "New.py",
    "App/\n": "App/",
}
BROWSER_PATTERNS = ["App/", DATA, "browser_*"]

# What test_groups.py needs in every group, and the workflow that runs the tests on Windows and Linux.
SCRIPT_FILES = (DATA, *(f".github/checks/{name}.py" for name in ("test_groups", "git_command", "report", "text_files",
    "file_kinds")))
WORKFLOW = ".github/workflows/tests.yml"


# A repo with FILES, in which a case can merge a change.
class RepoCase(unittest.TestCase):
    # Gives each case a repo with FILES.
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.git("init", "-q")
        self.commit(FILES)

    # What git printed for the arguments in the repo.
    def git(self, *arguments):
        return git("-C", str(self.folder), *AUTHOR, *arguments).decode(ENCODING).strip()

    # Writes the texts to the files at the paths, deletes each file whose text is None, and commits that.
    def commit(self, texts):
        for path, text in texts.items():
            file = self.folder / path
            file.parent.mkdir(parents=True, exist_ok=True)

            if text is None:
                file.unlink()
            else:
                file.write_text(text, encoding=ENCODING)

        self.git("add", "--all")
        self.git("commit", "-q", "-m", "Change")

    # Merges a commit with the texts into the base, which gets the file App/Base.ts in the meantime.
    def merge(self, texts):
        base = self.git("rev-parse", "HEAD")
        self.commit(texts)
        head = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "--detach", base)
        self.commit({"App/Base.ts": head})
        self.git("merge", "-q", "--no-ff", "-m", "Merge", head)

    # Runs the script in the repo with the arguments and variables. Returns its exit code, its log and its outputs.
    def run_script(self, *arguments, **variables):
        with tempfile.TemporaryDirectory() as folder:
            outputs = Path(folder, "outputs.txt")
            outputs.touch()
            run = subprocess.run([sys.executable, "-B", SCRIPT, *arguments], cwd=self.folder, text=True,
                stdout=subprocess.PIPE, env={**os.environ, "GITHUB_OUTPUT": str(outputs), **variables})
            return run.returncode, run.stdout, outputs.read_text(encoding=ENCODING)


# Whether a merge changes a file that a group uses.
class DecisionCases(RepoCase):
    # Merges the texts, and checks which of the changed files the desktop group uses.
    def check_used(self, expected, texts):
        self.merge(texts)
        self.assertEqual((expected, ["App/", DATA]), used_changes("desktop", *changes(self.folder, "HEAD")))

    # Files of other groups and of none count for nothing, also a new one that an entry covers.
    def test_files_of_other_groups_are_not_used(self):
        self.check_used([], {"README.md": None, "App/Notes.md": "changed", "browser_new.py": "new"})

    # A file of the group counts, and so does one without an entry.
    def test_files_of_the_group_and_files_without_an_entry_are_used(self):
        self.check_used(["App/New.ts", "New.py"], {"App/New.ts": "new", "New.py": "new", "README.md": "changed"})

    # A file of the group that moves to the name of an unused one counts by its old path.
    def test_a_used_file_that_moves_is_used(self):
        self.check_used(["App/Page.ts"], {"App/Page.ts": None, "browser_moved.py": FILES["App/Page.ts"]})

    # A deleted file counts.
    def test_a_used_file_that_goes_is_used(self):
        self.check_used(["App/Page.ts"], {"App/Page.ts": None})

    # A pull request that takes the group from a file still runs its tests for the file and for the change of DATA.
    def test_the_first_parent_decides(self):
        self.check_used([DATA, "App/Page.ts"], {DATA: f"{SMALL_DATA}App/Page.ts\n", "App/Page.ts": "changed"})

    # Without DATA in the first parent every file counts.
    def test_a_parent_without_data_uses_every_file(self):
        self.commit({DATA: None})
        self.merge({DATA: SMALL_DATA, "README.md": "changed"})
        self.assertEqual(([DATA, "README.md"], []), used_changes("desktop", *changes(self.folder, "HEAD")))

    # A commit that the repo does not hold is an error.
    def test_a_missing_commit_is_an_error(self):
        with self.assertRaises(subprocess.CalledProcessError):
            changes(self.folder, "0" * 40)


# What the commands do.
class CommandCases(RepoCase):
    # The log names the tests of each group with what decided, and the outputs name the group without tests.
    def test_decide_explains_each_group_and_sets_the_outputs(self):
        self.merge({"browser_page.py": "changed"})
        exit_code, log, outputs = self.run_script("decide", "browser", "desktop")
        self.assertEqual((0, "desktop-left-out=yes\n"), (exit_code, outputs))
        self.assertEqual(f"Runs: {TESTS['browser']}\nThese changed files need them:\n  browser_page.py\n"
            f"Left out: {TESTS['desktop']}\nThese tests use none of the changed files. A change of these would have "
            f"run them:\n  App/\n  {DATA}\n", log)

    # When the entries of the first parent cannot be read, both groups run, also for the change that repairs them. One
    # warning names DATA, that commit and the fault.
    def test_decide_runs_every_group_without_readable_entries(self):
        for text, fault in UNREADABLE.items():
            with self.subTest(text=text):
                self.commit({DATA: text})
                self.merge({DATA: SMALL_DATA, "README.md": text})
                exit_code, log, outputs = self.run_script("decide", "browser", "desktop")
                self.assertEqual((0, ""), (exit_code, outputs))
                self.assertEqual(2, log.count(f"These changed files need them:\n  {DATA}\n  README.md\n"))
                self.assertEqual(1, log.count("::warning::"))
                warning = log.partition("Runs: ")[0]
                self.assertIn(f"{DATA} of the base commit {self.git('rev-parse', 'HEAD^1')} cannot be read", warning)
                self.assertIn(fault, warning)

    # A decision that fails, as on a commit without a parent, sets no output.
    def test_a_failed_decision_sets_no_output(self):
        exit_code, _, outputs = self.run_script("decide", "browser", "desktop")
        self.assertEqual((1, ""), (exit_code, outputs))

    # The files of other groups and of none go. Those of the group and one without an entry stay.
    def test_remove_deletes_the_unused_files(self):
        self.commit({"New.py": "new"})
        exit_code, _, _ = self.run_script("remove", "desktop", GITHUB_ACTIONS="true")
        self.assertEqual(0, exit_code)
        self.assertEqual({DATA, "App/Page.ts", "New.py"},
            {path for path in (*FILES, "New.py") if (self.folder / path).exists()})

    # Outside GitHub Actions and for an unknown group every file stays.
    def test_remove_refuses(self):
        for group, actions in (("desktop", ""), ("unknown", "true")):
            with self.subTest(group=group):
                self.assertEqual(1, self.run_script("remove", group, GITHUB_ACTIONS=actions)[0])
                self.assertTrue(all((self.folder / path).exists() for path in FILES))

    # The check passes when every file has an entry and every entry decides a file.
    def test_check_passes(self):
        self.assertEqual(0, self.run_script("check")[0])

    # The check names a file without an entry, DATA and every heading to choose from.
    def test_check_fails_on_a_file_without_an_entry(self):
        self.commit({"New.py": "new"})
        exit_code, log, _ = self.run_script("check")
        self.assertEqual(1, exit_code)
        self.assertIn(f"::error::1 files without an entry in {DATA}\nNew.py\n", log)
        self.assertTrue(all(f"\n  {heading}: " in log for heading in (*TESTS, NONE)))

    # The check names an entry whose file is gone, to be deleted, and apart from it one whose files a later entry
    # decides, to be moved below that one.
    def test_check_fails_on_an_entry_that_decides_no_file(self):
        self.commit({"README.md": None, DATA: f"{SMALL_DATA}browser_page.*\n"})
        exit_code, log, _ = self.run_script("check")
        self.assertEqual(1, exit_code)
        self.assertIn(f"::error::1 entries in {DATA} that cover no file\nREADME.md below [{NONE}]\nDelete each", log)
        self.assertIn(f"decide its files\nbrowser_* below [browser]: browser_page.* below [{NONE}]\nMove each", log)

    # The check fails with one error that names DATA and what cannot be read.
    def test_check_fails_on_unreadable_entries(self):
        for text, fault in UNREADABLE.items():
            with self.subTest(text=text):
                self.commit({DATA: text})
                exit_code, log, _ = self.run_script("check")
                self.assertEqual((1, 1), (exit_code, log.count("::error::")))
                self.assertIn(DATA, log)
                self.assertIn(fault, log)


# The entries of the checkout.
class CheckoutCases(unittest.TestCase):
    # The files that decide belong to each group that they decide for, so that a change of them runs its tests.
    def test_the_deciding_files_belong_to_their_groups(self):
        entries = read_entries(Path(DATA).read_text(encoding=ENCODING))

        for path, groups in (*((path, [*TESTS]) for path in SCRIPT_FILES), (WORKFLOW, ["browser", "desktop"])):
            with self.subTest(path=path):
                self.assertEqual(groups, [group for group in TESTS if is_used(group, path, entries)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
