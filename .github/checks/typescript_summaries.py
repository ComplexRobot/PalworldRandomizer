# Usage: python -B .github/checks/typescript_summaries.py, in the job typescript-tests of tests.yml after each step that
# runs TypeScript tests.
# Fails unless every folder of PalworldRandomizer.DomRenderer and of .github/checks that holds test files has a TAP
# summary for each kind of them, *.test.ts and *.test.tsx, and each summary counts at least one test, no failed one and
# no file without a test.
# typescript_tests.sh, typescript_rules.sh and typescript_checks.sh write the summaries to <folder>.<ts or tsx>.tap in
# the runner's temporary folder, so a summary is missing when one of them ended in success before its tests ran, and
# when no step runs the tests of a folder. The folders come from the test files that git tracks. Prints the count of
# tests of each summary that passes.
import itertools
import operator
import os
import pathlib
import re

from file_kinds import CHECKS, RENDERER
from git_command import git
from report import fail, fail_on_any
from text_files import ENCODING, NUL

# The path of a test file: the renderer or the folder of the checks, its path in there and its kind.
TEST_FILE = re.compile(rf"({re.escape(RENDERER)}|{re.escape(CHECKS)})/(.+\.test\.(tsx?))")

# The name of a passed test at the top level of a TAP summary.
PASSED = re.compile(r"^ok \d+ - (.*)$", re.MULTILINE)

# The folder and the kind of a test file, of the three values that folder_path_and_kind gives.
FOLDER_AND_KIND = operator.itemgetter(0, 2)


# The first folder of the test file in the renderer or the checks, its path in there and its kind, from what TEST_FILE
# found. A test file that lies in no folder there gets the renderer or the checks itself, for which no step leaves a
# summary.
def folder_path_and_kind(match):
    root, path, kind = match.groups()
    return "/".join([root, *path.split("/")[:-1][:1]]), path, kind


# The test files among the paths of the repo, by their folder and kind, each as its path in the renderer or the checks.
def test_files(paths):
    tests = sorted(map(folder_path_and_kind, filter(None, map(TEST_FILE.fullmatch, paths))), key=FOLDER_AND_KIND)
    return {place: [path for _, path, _ in files] for place, files in itertools.groupby(tests, FOLDER_AND_KIND)}


# The number that the TAP summary gives at its end under the name, or None when it gives none.
def count(summary, name):
    counts = re.findall(rf"^# {name} (\d+)$", summary, re.MULTILINE)
    return int(counts[-1]) if counts else None


# The test files that registered no test. The test runner counts such a file as a passed test with the path of the file
# that it ran, in which TAP writes each backslash twice. For a component test that file is its bundle.
def files_without_test(summary, files):
    passed = {name.replace("\\\\", "/") for name in PASSED.findall(summary)}
    return [file for file in files if re.sub(r"\.tsx$", ".mjs", file) in passed]


# What is wrong with the TAP summary at the path, or None when it counts at least one test, no failed one and none of
# the test files as a test.
def problem(path, files):
    if not path.is_file():
        return "no step left a TAP summary of them"

    summary = path.read_text(encoding=ENCODING)
    tests = count(summary, "tests")

    if not tests:
        return "their TAP summary counts no test"

    if count(summary, "fail") != 0:
        return "their TAP summary does not count 0 failed tests"

    if empty := files_without_test(summary, files):
        return f"these files hold no test that ran: {', '.join(empty)}"

    print(f"{path.name}: {tests} tests, none failed.")
    return None


# What is wrong with the summaries that lie in summary_folder: one for the test files of each folder and kind.
def problems(files, summary_folder):
    found = {(folder, kind): problem(pathlib.Path(summary_folder, f"{pathlib.PurePosixPath(folder).name}.{kind}.tap"),
        paths) for (folder, kind), paths in files.items()}
    return [f"The tests *.test.{kind} in {folder}: {wrong}"
        for (folder, kind), wrong in found.items() if wrong]


# Judges the summaries in the runner's temporary folder.
def main():
    files = test_files(git("ls-files", "-z").decode(ENCODING).split(NUL))

    if not files:
        fail(f"No TypeScript test file found in {RENDERER} and {CHECKS}")

    fail_on_any(problems(files, os.environ["RUNNER_TEMP"]),
        "folders and kinds of TypeScript tests that did not run or did not pass", "Read the step of each folder.")


if __name__ == "__main__":
    main()
