# Usage: python -B .github/checks/test_groups_cases.py, in a job of GitHub, in a checkout, with PyYAML from PyPI on the
# PYTHONPATH.
# Tests of test_groups.py and run_group.sh in small repos of their own, and of the entries and the jobs of the checkout.
# Exits with 1 when one fails.
import contextlib
import io
import itertools
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_groups
from file_kinds import RENDERER
from git_command import git
from macos_jobs import jobs_of
from report import fail
from test_groups import DATA, MAC, NONE, SETS, TESTS, files_and_patterns, groups_of, needed_groups, paths, read_entries
from text_files import ENCODING
from typescript_summaries import FOLDER_GROUPS, test_files

SCRIPT = test_groups.__file__
RUN_GROUP = ".github/checks/run_group.sh"
AUTHOR = ("-c", "user.name=Cases", "-c", "user.email=cases@localhost")
SMALL_DATA = f"""# Two headings.
[App]
App/ = browser desktop mac
App/*.md App/*.txt = {NONE}
Everything.txt = {" ".join(TESTS)}
{DATA} = {NONE}

[Rest]
browser_* =
    browser
README.md = {NONE}
*.settings = desktop mac format
"""
FILES = {DATA: SMALL_DATA, "App/Page.ts": "1", "App/Notes.md": "2", "App/List.txt": "3", "Everything.txt": "4",
    "browser_page.py": "5", "README.md": "6"}
# The patterns of the entries of the desktop group.
DESKTOP_PATTERNS = ["App/", "Everything.txt", "*.settings"]
# Texts of DATA that cannot be read, each with what the message about it names: a heading that stands twice, an entry
# that does, an entry with an unknown group, as after a group went, one without a group, one with NONE beside a group,
# one without an equals sign, as in the old form of DATA, and one without a heading.
UNREADABLE = {
    f"{SMALL_DATA}[App]\nNew.py = browser\n": "'App'",
    f"{SMALL_DATA}README.md = browser\n": "'README.md'",
    SMALL_DATA.replace("= desktop mac", "= desktops mac"): "*.settings",
    f"{SMALL_DATA}New.py =\n": "New.py",
    f"{SMALL_DATA}New.py = {NONE} browser\n": "New.py",
    "[browser desktop]\nApp/\n\n[none]\nREADME.md\n": "App/",
    "App/ = browser\n": "App/",
}

# The files whose change can alter every choice, and those besides whose change can alter the tests of every group that
# WORKFLOW runs.
SCRIPT_FILES = tuple(f".github/checks/{name}.py" for name in ("test_groups", "git_command", "report", "text_files",
    "file_kinds"))
WORKFLOW = ".github/workflows/tests.yml"
RUN_FILES = (WORKFLOW, RUN_GROUP, ".github/checks/text_list.sh")

# The job of the choice, and the one that waits for another job than it.
CHOICE = "test-choice"
SECOND_JOB = "browser-cases"
# The jobs with a check that runs for every pull request.
CONSTANT_JOBS = {"merge-check", "crates", "text-checks", "npm-faults", "nuget-faults"}
# The steps with a condition that names a group, by that group. A step that runs RUN_GROUP needs none.
CHOSEN_STEPS = {
    "build": ("Remove the files that the build and the start of its app do not use", "Build",
        "Start the desktop app as Visual Studio does"),
    "csharp-style": ("C# style cases",),
    "format-cases": ("Install EditorConfig from PyPI", "Format passing and failing cases"),
    "typescript-summaries": ("Remove only the files that the cases of the TAP summaries do not use",
        "TAP summaries passing and failing cases"),
    "unused-modules": ("Remove only the files that the look for unused modules does not use",
        "TypeScript unused modules, exports, types and packages"),
}
# How the steps of WORKFLOW name a group: in brackets in a condition, and behind RUN_GROUP or the removal of files.
CONDITION_GROUP = re.compile(r"\[([\w-]+)\]")
SCRIPT_GROUP = re.compile(r"(?:run_group\.sh|test_groups\.py remove) ([\w-]+)")
REMOVAL = "test_groups.py remove"
# A step of WORKFLOW with the tests of a folder of the renderer: its group and the folder, or no folder for the rules.
FOLDER_STEP = re.compile(r"run_group\.sh ([\w-]+) bash \S+/typescript_(?:rules|tests)\.sh ?(\w*)")
RULES_FOLDER = "Lint"
# Where the groups that the choice left out stand in a job's condition, and where in a step of a job with LEFT_OUT.
JOB_CHOICE = f"needs.{CHOICE}.outputs.left-out"
STEP_CHOICE = "env.LEFT_OUT"


# The condition that holds unless each of the groups is left out, by what stands at the place.
def condition(place, groups):
    left_out = " && ".join(f"contains({place}, '[{group}]')" for group in groups)
    return f"!({left_out})" if len(groups) > 1 else f"!{left_out}"


# The groups that the step names, in their order.
def groups_in(step):
    return [*CONDITION_GROUP.findall(step.get("if", "")), *SCRIPT_GROUP.findall(step.get("run", ""))]


# Whether the step leaves itself out by the choice or removes files, which run_group.sh does for the other steps.
def is_own_choice(step):
    return CONDITION_GROUP.search(step.get("if", "")) is not None or REMOVAL in step.get("run", "")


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
        self.git("commit", "-q", "--allow-empty", "-m", "Change")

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


# For which files a group needs its tests after a merge.
class DecisionCases(RepoCase):
    # Merges the texts, and checks for which files the group needs its tests.
    def check_used(self, expected, texts, group="desktop"):
        self.merge(texts)
        self.assertEqual(expected, files_and_patterns(group, *needed_groups(self.folder, "HEAD"))[0])

    # The files for which any group needs its tests after the merge, each with these groups.
    def needs(self):
        return {path: groups for path, groups in needed_groups(self.folder, "HEAD")[0].items() if groups}

    # Files of other groups and of none count for nothing, also a new one that an entry covers.
    def test_files_of_other_groups_are_not_used(self):
        self.check_used([], {"README.md": None, "App/Notes.md": "changed", "browser_new.py": "new"})

    # A file of the group counts, also a new one that an entry covers.
    def test_files_of_the_group_are_used(self):
        self.check_used(["App/New.ts", "App/Page.ts"], {"App/New.ts": "new", "App/Page.ts": "changed",
            "README.md": "changed"})

    # A file of the group that moves to the name of an unused one counts by its old path.
    def test_a_used_file_that_moves_is_used(self):
        self.check_used(["App/Page.ts"], {"App/Page.ts": None, "browser_moved.py": FILES["App/Page.ts"]})

    # A deleted file counts.
    def test_a_used_file_that_goes_is_used(self):
        self.check_used(["App/Page.ts"], {"App/Page.ts": None})

    # The first file for a pattern that covers no file yet counts, also in a folder whose entry leaves the group out.
    def test_the_first_settings_file_is_used(self):
        self.check_used(["App/Notes.settings", "new.settings"], {"App/Notes.settings": "1", "new.settings": "1"},
            "format")

    # A new file with an entry of its own counts for the groups of that entry alone.
    def test_a_new_file_is_used_by_the_groups_of_its_entry(self):
        self.merge({"New.py": "new", DATA: f"{SMALL_DATA}New.py = desktop\n"})
        self.assertEqual({"New.py": {"desktop"}}, self.needs())

    # An unchanged file counts for each group that its entry gains or loses, and for no other one.
    def test_a_file_counts_for_the_groups_that_its_entry_gains_or_loses(self):
        for old, new in ((NONE, "desktop"), ("desktop", NONE), ("browser desktop", "browser")):
            with self.subTest(old=old, new=new):
                self.commit({DATA: SMALL_DATA.replace(f"README.md = {NONE}", f"README.md = {old}")})
                self.merge({DATA: SMALL_DATA.replace(f"README.md = {NONE}", f"README.md = {new}")})
                self.assertEqual({"README.md": {"desktop"}}, self.needs())

    # A changed file counts by the old entry too when the pull request takes the group from it.
    def test_a_changed_file_counts_by_its_old_entry(self):
        self.check_used(["App/Page.ts"], {DATA: f"{SMALL_DATA}App/Page.ts = {NONE}\n", "App/Page.ts": "changed"})

    # A change of DATA that leaves the groups of every file as they are counts for none.
    def test_a_changed_comment_in_the_data_is_not_used(self):
        self.merge({DATA: f"# Another comment.\n{SMALL_DATA}"})
        self.assertEqual({}, self.needs())

    # A group that only the entries of the pull request name needs its tests for each file that they give it.
    def test_a_new_group_uses_the_files_of_its_entries(self):
        self.commit({DATA: SMALL_DATA.replace(" desktop", "")})
        self.check_used(["App/Base.ts", "App/Page.ts", "Everything.txt"], {DATA: SMALL_DATA})

    # When DATA cannot be read or is missing in the first parent or in the merge, every changed file counts for every
    # group. One warning names that commit.
    def test_without_readable_entries_every_changed_file_is_used(self):
        for text in (*UNREADABLE, None):
            for old, new, commit in ((text, SMALL_DATA, "HEAD^1"), (SMALL_DATA, text, "HEAD")):
                with self.subTest(text=text, commit=commit), contextlib.redirect_stdout(io.StringIO()) as log:
                    self.commit({DATA: old, "README.md": old or ""})
                    self.merge({DATA: new, "README.md": new or ""})
                    self.assertEqual({path: {*TESTS} for path in (DATA, "README.md")}, self.needs())
                    self.assertEqual(1, log.getvalue().count("::warning::"))
                    self.assertIn(self.git("rev-parse", commit), log.getvalue())
                    self.commit({DATA: SMALL_DATA})

    # A commit that the repo does not hold is an error.
    def test_a_missing_commit_is_an_error(self):
        with self.assertRaises(subprocess.CalledProcessError):
            needed_groups(self.folder, "0" * 40)


# What the commands do.
class CommandCases(RepoCase):
    # The log names the tests of each group with what decided, and the output names each group without tests.
    def test_decide_explains_each_group_and_sets_the_output(self):
        self.merge({"browser_page.py": "changed"})
        exit_code, log, outputs = self.run_script("decide")
        left_out = "".join(f"[{group}]" for group in TESTS if group != "browser")
        self.assertEqual((0, f"left-out={left_out}\n"), (exit_code, outputs))
        patterns = "".join(f"  {pattern}\n" for pattern in DESKTOP_PATTERNS)
        self.assertTrue(log.startswith(f"Runs: {TESTS['browser']}\nThe pull request changes these files, or whether "
            f"these tests use them:\n  browser_page.py\nLeft out: {TESTS['desktop']}\nThese tests use none of the "
            f"changed files. A change of these would have run them:\n{patterns}Left out: "))
        self.assertTrue(all(f"Left out: {tests}\n" in log for group, tests in TESTS.items() if group != "browser"))

    # When the entries of the first parent cannot be read, the output names no group.
    def test_decide_leaves_out_nothing_without_readable_entries(self):
        self.commit({DATA: next(iter(UNREADABLE))})
        self.merge({DATA: SMALL_DATA})
        exit_code, log, outputs = self.run_script("decide")
        self.assertEqual((0, "left-out=\n", len(TESTS)), (exit_code, outputs, log.count("Runs: ")))

    # A decision that fails, as on a commit without a parent, sets no output.
    def test_a_failed_decision_sets_no_output(self):
        exit_code, _, outputs = self.run_script("decide")
        self.assertEqual((1, ""), (exit_code, outputs))

    # A decision that stops at its last group sets no output either.
    def test_a_decision_that_stops_halfway_sets_no_output(self):
        self.merge({"browser_page.py": "changed"})
        output = self.folder / "output.txt"
        stop = mock.patch.object(test_groups, "explanation", side_effect=[*[""] * (len(TESTS) - 1), InterruptedError])

        with contextlib.chdir(self.folder), mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}), stop:
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(InterruptedError):
                test_groups.decide()

        self.assertFalse(output.exists())

    # The files of other groups and of none go, and so does one without an entry. Those of the group stay.
    def test_remove_deletes_the_unused_files(self):
        self.commit({"New.py": "new"})
        exit_code, _, _ = self.run_script("remove", "desktop", GITHUB_ACTIONS="true")
        self.assertEqual(0, exit_code)
        self.assertEqual({"App/Page.ts", "Everything.txt"}, {path for path in (*FILES, "New.py")
            if (self.folder / path).exists()})

    # Outside GitHub Actions and for an unknown group every file stays.
    def test_remove_refuses(self):
        for group, actions in (("desktop", ""), ("unknown", "true")):
            with self.subTest(group=group):
                self.assertEqual(1, self.run_script("remove", group, GITHUB_ACTIONS=actions)[0])
                self.assertTrue(all((self.folder / path).exists() for path in FILES))

    # The check passes when every file has an entry and every entry decides a file, but for one that starts with *.
    def test_check_passes(self):
        self.assertEqual(0, self.run_script("check")[0])

    # The check names a file without an entry, DATA and every group and word to choose from.
    def test_check_fails_on_a_file_without_an_entry(self):
        self.commit({"New.py": "new"})
        exit_code, log, _ = self.run_script("check")
        self.assertEqual(1, exit_code)
        self.assertIn(f"::error::1 files without an entry in {DATA}\nNew.py\n", log)
        self.assertTrue(all(f"\n  {name}: " in log for name in (*TESTS, *SETS, NONE)))

    # The check names an entry whose file is gone, to be deleted, and apart from it one whose files a later entry
    # decides, to be moved below that one.
    def test_check_fails_on_an_entry_that_decides_no_file(self):
        self.commit({"README.md": None, DATA: f"{SMALL_DATA}browser_page.* = {NONE}\n"})
        exit_code, log, _ = self.run_script("check")
        self.assertEqual(1, exit_code)
        self.assertIn(f"::error::1 entries in {DATA} that cover no file\nREADME.md = {NONE}\nDelete each", log)
        self.assertIn(f"decide its files\nbrowser_* = browser: browser_page.* = {NONE}\nMove each", log)

    # The check names a group that no entry names, though one entry stands for all groups.
    def test_check_fails_on_a_group_without_files(self):
        self.commit({DATA: SMALL_DATA.replace(" shared-mac", "")})
        exit_code, log, _ = self.run_script("check")
        self.assertEqual(1, exit_code)
        self.assertIn(f"::error::1 groups that no entry in {DATA} names\nshared-mac\n", log)

    # The check fails with one error that says that DATA is missing.
    def test_check_fails_without_the_data(self):
        self.commit({DATA: None})
        exit_code, log, _ = self.run_script("check")
        self.assertEqual((1, 1), (exit_code, log.count("::error::")))
        self.assertIn(f"::error::{DATA} is missing. ", log)

    # The check fails with one error that names DATA and what cannot be read.
    def test_check_fails_on_unreadable_entries(self):
        for text, fault in UNREADABLE.items():
            with self.subTest(text=text):
                self.commit({DATA: text})
                exit_code, log, _ = self.run_script("check")
                self.assertEqual((1, 1), (exit_code, log.count("::error::")))
                self.assertIn(f"::error::{DATA} cannot be read: ", log)
                self.assertIn(fault, log)


# What run_group.sh does in a repo that holds the scripts too.
class RunCases(RepoCase):
    # Adds the scripts and the entries that they need to the repo.
    def setUp(self):
        super().setUp()
        scripts = {path: Path(path).read_text(encoding=ENCODING) for path in (*SCRIPT_FILES, *RUN_FILES)}
        self.commit({**scripts, ".gitattributes": "*.ts text\n*.md text\n", DATA: f"{SMALL_DATA}.git* = all\n"})
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temporary = temporary.name

    # Runs the command for the desktop group in the folder App of the repo, with the names in LEFT_OUT. Returns the exit
    # code and the log.
    def run_group(self, left_out, command):
        run = subprocess.run(["bash", f"../{RUN_GROUP}", "desktop", "bash", "-c", command], cwd=self.folder / "App",
            text=True, stdout=subprocess.PIPE, env={**os.environ, "GITHUB_ACTIONS": "true", "LEFT_OUT": left_out,
            "RUNNER_TEMP": self.temporary})
        return run.returncode, run.stdout

    # The command runs in its folder without the unused files, which the last commit and files.txt lack too. Its exit
    # code counts. Then every tracked file is back as it was, and a new file stays.
    def test_the_command_runs_without_the_unused_files(self):
        head = self.git("rev-parse", "HEAD")
        exit_code, log = self.run_group("[desktop-cases][browser]", "ls; tr '\\0' '\\n' < $RUNNER_TEMP/files.txt; "
            "git status --porcelain; echo 9 > Page.ts; touch New.ts; exit 3")
        self.assertEqual(3, exit_code)
        self.assertEqual(["Page.ts", "App/Page.ts"], log.splitlines()[1:])
        self.assertEqual((head, "?? App/New.ts"), (self.git("rev-parse", "HEAD"), self.git("status", "--porcelain")))

    # A left-out group runs nothing and passes.
    def test_a_left_out_group_runs_nothing(self):
        exit_code, log = self.run_group("[browser][desktop]", "echo ran")
        self.assertEqual(0, exit_code)
        self.assertTrue(log.startswith("Left out: "))
        self.assertNotIn("ran\n", log)


# The entries and the jobs of the checkout.
class CheckoutCases(unittest.TestCase):
    # Reads the jobs once for each case.
    def setUp(self):
        self.jobs = jobs_of(Path(WORKFLOW))
        self.groups = {name: [*dict.fromkeys(group for step in job["steps"] for group in groups_in(step))]
            for name, job in self.jobs.items()}

    # A change of a file that the choice or the groups need runs every group that it can alter.
    def test_the_files_of_the_choice_run_every_group(self):
        entries = read_entries(Path(DATA).read_text(encoding=ENCODING))

        for path, groups in (*((path, {*TESTS}) for path in SCRIPT_FILES),
            *((path, {*TESTS} - {MAC}) for path in RUN_FILES)):
            with self.subTest(path=path):
                self.assertEqual(groups, groups_of(path, entries), f"The entry of {path} in {DATA} must name them.")

    # The jobs run every group but the one of the Mac.
    def test_every_group_has_a_job(self):
        self.assertEqual({*TESTS} - {MAC}, {*itertools.chain.from_iterable(self.groups.values())},
            f"The steps of {WORKFLOW} must run each group of TESTS in test_groups.py, and no other.")

    # Each job waits for the choice and starts only after its success, because its condition calls no function such as
    # cancelled(). It is left out only when each of its groups is, and a job with a constant check never is.
    def test_each_job_starts_by_the_choice(self):
        for name in self.jobs.keys() - {CHOICE, SECOND_JOB}:
            with self.subTest(job=name):
                self.assertTrue(name in CONSTANT_JOBS or self.groups[name], f"No step of the job {name} in {WORKFLOW} "
                    "names a group. If it must run for every pull request, add it to CONSTANT_JOBS of "
                    "test_groups_cases.py.")
                job = self.jobs[name]
                expected = None if name in CONSTANT_JOBS else f"${{{{ {condition(JOB_CHOICE, self.groups[name])} }}}}"
                self.assertEqual((CHOICE, expected), (job.get("needs"), job.get("if")),
                    f"needs and if of the job {name} in {WORKFLOW} must be these.")

    # SECOND_JOB starts also after a failed job, but not when the choice failed or left out the job before it.
    def test_the_second_job_starts_only_after_the_first(self):
        job = self.jobs[SECOND_JOB]
        self.assertEqual(("browser-start", "${{ !cancelled() && needs.browser-start.result != 'skipped' }}"),
            (job.get("needs"), job.get("if")), f"needs and if of the job {SECOND_JOB} in {WORKFLOW} must be these.")

    # Each step of CHOSEN_STEPS has a condition with its group, and no other condition of a step names one.
    def test_the_steps_name_their_groups(self):
        found = {step["name"]: CONDITION_GROUP.findall(step["if"]) for job in self.jobs.values()
            for step in job["steps"] if CONDITION_GROUP.search(step.get("if", ""))}
        self.assertEqual({name: [group] for group, names in CHOSEN_STEPS.items() for name in names}, found,
            f"CHOSEN_STEPS of test_groups_cases.py and the conditions of the steps in {WORKFLOW} must name the same.")

    # A job that can start without one of its groups hands the choice to its steps, and each step that leaves itself out
    # or removes files does so for its own group.
    def test_the_steps_of_a_shared_job_are_left_out_by_their_groups(self):
        for name, groups in self.groups.items():
            if len(groups) < (1 if name in CONSTANT_JOBS else 2):
                continue

            with self.subTest(job=name):
                self.assertEqual({"LEFT_OUT": f"${{{{ {JOB_CHOICE} }}}}"}, self.jobs[name].get("env"))

                for step in filter(is_own_choice, self.jobs[name]["steps"]):
                    own = condition(STEP_CHOICE, groups_in(step)[-1:])
                    self.assertIn(step.get("if"), [f"${{{{ {start}{own} }}}}" for start in ("", "!cancelled() && ")])

    # Each test file of the renderer is used by the group of its folder, which would otherwise remove it unnoticed.
    def test_each_test_file_is_used_by_the_group_of_its_folder(self):
        entries = read_entries(Path(DATA).read_text(encoding=ENCODING))

        for (folder, _), files in test_files(paths(".", "ls-files", "-z")).items():
            group = FOLDER_GROUPS.get(folder)

            with self.subTest(folder=folder):
                self.assertIsNotNone(group, "The folder needs a group in FOLDER_GROUPS of typescript_summaries.py.")
                self.assertEqual([], [file for file in files if group not in groups_of(f"{RENDERER}/{file}", entries)],
                    f"The entry of each in {DATA} must name {group}.")

    # typescript_summaries.py gives each folder the group whose step runs its tests.
    def test_the_steps_run_the_groups_of_their_folders(self):
        steps = [step.get("run", "") for job in self.jobs.values() for step in job["steps"]]
        self.assertEqual(FOLDER_GROUPS, {folder or RULES_FOLDER: group for group, folder in
            itertools.chain.from_iterable(map(FOLDER_STEP.findall, steps))},
            f"FOLDER_GROUPS of typescript_summaries.py and the steps in {WORKFLOW} must name the same groups.")

    # The word typescript-folders stands for the group of each folder of the renderer but RULES_FOLDER.
    def test_the_word_for_the_folders_names_their_groups(self):
        self.assertEqual({group for folder, group in FOLDER_GROUPS.items() if folder != RULES_FOLDER},
            {*SETS["typescript-folders"]},
            "SETS of test_groups.py and FOLDER_GROUPS of typescript_summaries.py must name the same groups.")


# Runs the cases, and says at the end what a failed one means.
def main():
    if not unittest.main(verbosity=2, exit=False).result.wasSuccessful():
        fail("No test of the pull request runs, because a case of the choice fails. The log above says which one and "
            f"why. Correct {DATA}, test_groups.py, run_group.sh or tests.yml.")


if __name__ == "__main__":
    main()
