# Usage: python -B .github/checks/typescript_summaries.py, in the job typescript-tests of tests.yml after
# typescript_rules.sh and typescript_checks.sh.
# Fails unless the folder of the lint rules in PalworldRandomizer.DomRenderer and every folder of .github/checks that
# holds files *.test.ts has a TAP summary of them, which counts at least one test, no failed one and no file without a
# test. Fails too when one of these folders holds a file *.test.tsx, because no step runs it there. The other tests of
# the renderer have a runner of their own, which leaves no summary.
# The two scripts write the summaries to <folder>.ts.tap in the runner's temporary folder, so a summary is missing when
# one of them ended in success before its tests ran, and when no step runs the tests of a folder. The folders come from
# the test files that git tracks. Prints the count of tests of each summary that passes.
import itertools
import operator
import os
import pathlib
import re

from file_kinds import CHECKS, RENDERER
from git_command import git
from report import fail, fail_on_any
from text_files import ENCODING, NUL

# The folder of the lint rules in the renderer.
LINT = "Lint"

# The path of a test file: the renderer or the folder of the checks, and its path in there.
TEST_FILE = re.compile(rf"({re.escape(RENDERER)}(?=/{LINT}/)|{re.escape(CHECKS)})/(.+\.test\.tsx?)")

# The name of a passed test at the top level of a TAP summary.
PASSED = re.compile(r"^ok \d+ - (.*)$", re.MULTILINE)

# The folder of a test file, of the two values that folder_and_path gives.
FOLDER = operator.itemgetter(0)


# The first folder of the test file in the renderer or the checks, and its path in there, from what TEST_FILE found. A
# test file that lies in no folder of the checks gets the checks itself, for which no step leaves a summary.
def folder_and_path(match):
    root, path = match.groups()
    return "/".join([root, *path.split("/")[:-1][:1]]), path


# The test files among the paths of the repo, by their folder, each as its path in the renderer or the checks.
def test_files(paths):
    tests = sorted(map(folder_and_path, filter(None, map(TEST_FILE.fullmatch, paths))), key=FOLDER)
    return {folder: [path for _, path in files] for folder, files in itertools.groupby(tests, FOLDER)}


# The number that the TAP summary gives at its end under the name, or None when it gives none.
def count(summary, name):
    counts = re.findall(rf"^# {name} (\d+)$", summary, re.MULTILINE)
    return int(counts[-1]) if counts else None


# The test files that registered no test. The test runner counts such a file as a passed test with the path of the file
# that it ran, in which TAP writes each backslash twice.
def files_without_test(summary, files):
    passed = {name.replace("\\\\", "/") for name in PASSED.findall(summary)}
    return [file for file in files if file in passed]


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


# What is wrong with the test files of a folder and with their summary, which lies in summary_folder.
def folder_problem(folder, files, summary_folder):
    if pages := [file for file in files if file.endswith(".tsx")]:
        return f"no step runs these component tests: {', '.join(pages)}"

    return problem(pathlib.Path(summary_folder, f"{pathlib.PurePosixPath(folder).name}.ts.tap"), files)


# What is wrong with the test files of each folder.
def problems(files, summary_folder):
    found = {folder: folder_problem(folder, paths, summary_folder) for folder, paths in files.items()}
    return [f"The tests in {folder}: {wrong}" for folder, wrong in found.items() if wrong]


# Judges the summaries in the runner's temporary folder.
def main():
    files = test_files(git("ls-files", "-z").decode(ENCODING).split(NUL))

    if not files:
        fail(f"No TypeScript test file found in {RENDERER}/{LINT} and {CHECKS}")

    fail_on_any(problems(files, os.environ["RUNNER_TEMP"]),
        "folders of TypeScript tests that did not run or did not pass", "Read the step of each folder.")


if __name__ == "__main__":
    main()
