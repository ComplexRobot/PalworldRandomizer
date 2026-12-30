# Usage: python -B .github/checks/typescript_summaries.py, in the job typescript-tests of tests.yml after each step that
# runs TypeScript tests.
# Fails unless every folder of PalworldRandomizer.DomRenderer that holds test files has a TAP summary for each kind of
# them, *.test.ts and *.test.tsx, and each summary counts at least one test, no failed one and no file without a test.
# LEFT_OUT holds every group that the choice of the tests left out, each in brackets, also one of another job. The
# folder of such a group needs no summary.
# typescript_tests.sh and typescript_rules.sh write the summaries to <folder>.<ts or tsx>.tap in the runner's temporary
# folder, so a summary is missing when one of them ended in success before its tests ran. The folders come from the test
# files that git tracks, so a folder whose tests no step runs fails too. Prints the count of tests of each summary that
# passes.
import itertools
import operator
import os
import pathlib
import re

from file_kinds import RENDERER
from git_command import git
from report import fail, fail_on_any
from text_files import ENCODING, NUL

# The path of a test file of the renderer: its path in the renderer, its first folder and its kind. A test file in no
# folder gives its own name as the folder, for which no step writes a summary.
TEST_FILE = re.compile(rf"{re.escape(RENDERER)}/(([^/]+?)(?:/.*)?\.test\.(tsx?))")

# The name of a passed test at the top level of a TAP summary.
PASSED = re.compile(r"^ok \d+ - (.*)$", re.MULTILINE)

# The group in TestGroups.gitattributes of the tests in each folder. Those of a folder without one are never left out.
FOLDER_GROUPS = {
    "Lint": "typescript-rules",
    "Notices": "license-notices",
    "PageReports": "page-reports",
    "RendererTests": "renderer-tests",
    "Tauri": "host-scripts",
    "UI": "ui",
}

# The folder and the kind of a test file, of the three parts that TEST_FILE finds.
FOLDER_AND_KIND = operator.itemgetter(1, 2)


# The test files among the paths of the repo, by their folder and kind, each as its path in the renderer.
def test_files(paths):
    tests = sorted((match.groups() for match in map(TEST_FILE.fullmatch, paths) if match), key=FOLDER_AND_KIND)
    return {place: [path for path, _, _ in files] for place, files in itertools.groupby(tests, FOLDER_AND_KIND)}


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


# What is wrong with the summaries that lie in the folder summaries: one for the test files of each folder and kind, but
# for a folder whose group is left out.
def problems(files, left_out, summaries):
    needed = {place: paths for place, paths in files.items() if f"[{FOLDER_GROUPS.get(place[0])}]" not in left_out}
    found = {(folder, kind): problem(pathlib.Path(summaries, f"{folder}.{kind}.tap"), paths)
        for (folder, kind), paths in needed.items()}
    return [f"The tests *.test.{kind} in {RENDERER}/{folder}: {wrong}"
        for (folder, kind), wrong in found.items() if wrong]


# Judges the summaries in the runner's temporary folder.
def main():
    files = test_files(git("ls-files", "-z", "--", RENDERER).decode(ENCODING).split(NUL))

    if not files:
        fail(f"No TypeScript test file found in {RENDERER}")

    fail_on_any(problems(files, os.environ["LEFT_OUT"], os.environ["RUNNER_TEMP"]),
        "folders and kinds of TypeScript tests that did not run or did not pass",
        "Read the step of each folder. A new folder needs a group in TESTS of test_groups.py, in the word "
        "typescript-folders and behind its files in TestGroups.gitattributes, and in FOLDER_GROUPS of "
        "typescript_summaries.py. In the job typescript-tests of tests.yml it needs its name in the condition and a "
        "step that runs typescript_tests.sh.")


if __name__ == "__main__":
    main()
