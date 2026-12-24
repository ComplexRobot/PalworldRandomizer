# Usage: python -B .github/checks/typescript_summaries.py, in the Windows build job after each step that runs TypeScript
# tests.
# Fails unless every folder of PalworldRandomizer.DomRenderer that holds test files has a TAP summary for each kind of
# them, *.test.ts and *.test.tsx, and each summary counts at least one test, no failed one and no file without a test.
# LEFT_OUT names a folder whose tests the job left out, or is empty, and that folder needs no summary.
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

# The folder and the kind of a test file, of the three parts that TEST_FILE finds.
GROUP = operator.itemgetter(1, 2)


# The test files of each folder and kind, by their paths in the renderer, without the folder that the job left out.
def test_groups(left_out):
    paths = git("ls-files", "-z", "--", RENDERER).decode(ENCODING).split(NUL)
    tests = sorted((match.groups() for match in map(TEST_FILE.fullmatch, paths) if match), key=GROUP)
    return {(folder, kind): [path for path, _, _ in files]
        for (folder, kind), files in itertools.groupby(tests, GROUP) if folder != left_out}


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


# Judges the summary of each group of test files.
def main():
    groups = test_groups(os.environ["LEFT_OUT"])

    if not groups:
        fail(f"No TypeScript test file found in {RENDERER}")

    results = {f"The tests *.test.{kind} in {RENDERER}/{folder}":
        problem(pathlib.Path(os.environ["RUNNER_TEMP"], f"{folder}.{kind}.tap"), files)
        for (folder, kind), files in groups.items()}
    fail_on_any([f"{tests}: {wrong}" for tests, wrong in results.items() if wrong],
        "groups of TypeScript tests that did not run or did not pass",
        "Read the step of each folder. Run a new folder with typescript_tests.sh in a step of its own.")


if __name__ == "__main__":
    main()
