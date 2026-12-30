# Usage: python -B .github/checks/typescript_summaries_cases.py, with Node.js on the PATH.
# Has the test runner of Node.js write the TAP summaries of test files that this script plants in a temporary folder,
# and tests what typescript_summaries.py says about them and about folders without a summary.
import contextlib
import io
import itertools
import pathlib
import subprocess
import tempfile
import unittest

from file_kinds import RENDERER
from text_files import ENCODING
from typescript_summaries import FOLDER_GROUPS, problem, problems, test_files

# A test file with a test, one with none and one whose test fails.
FULL = 'import { test } from "node:test";\ntest("passes", () => {});'
EMPTY = "export {};"
FAILING = 'import { test } from "node:test";\ntest("fails", () => { throw new Error("planted"); });'

# The end of the TAP summary of one passed test.
PASSED_SUMMARY = "# tests 1\n# fail 0\n"

# A group of another job, whose name holds that of the group ui.
OTHER_GROUP = "build"


# The path of the file that the test runner gets for the test file: that of its bundle for a component test.
def path_that_runs(file):
    return file.replace(".test.tsx", ".test.mjs")


# What typescript_summaries.py says about the summary of the test files, which come as their paths and texts.
def problem_with(files):
    with tempfile.TemporaryDirectory() as folder:
        for file, text in files.items():
            path = pathlib.Path(folder, path_that_runs(file))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding=ENCODING)

        summary = pathlib.Path(folder, "UI.tap")

        with open(summary, "wb") as output:
            subprocess.run(["node", "--test", "--test-reporter=tap", *map(path_that_runs, files)], cwd=folder,
                stdout=output)

        return problem(summary, list(files))


# The cases of problem.
class SummaryCases(unittest.TestCase):
    # Files that each hold a test pass.
    def test_files_with_tests(self):
        self.assertIsNone(problem_with({"UI/First.test.ts": FULL, "UI/Inner/Second.test.ts": FULL}))

    # A module without a test is named, although the file beside it holds one.
    def test_module_without_test(self):
        found = problem_with({"UI/First.test.ts": FULL, "UI/Inner/Second.test.ts": EMPTY})
        self.assertEqual(found, "these files hold no test that ran: UI/Inner/Second.test.ts")

    # A component test without a test is named as the file that the bundler read.
    def test_component_without_test(self):
        found = problem_with({"UI/First.test.tsx": FULL, "UI/Second.test.tsx": EMPTY})
        self.assertEqual(found, "these files hold no test that ran: UI/Second.test.tsx")

    # A test that carries the name of a test file is a test.
    def test_test_with_the_name_of_a_file(self):
        self.assertIsNone(problem_with({"UI/First.test.ts": FULL.replace("passes", "First.test.ts")}))

    # A failed test is a problem.
    def test_failed_test(self):
        found = problem_with({"UI/First.test.ts": FULL, "UI/Second.test.ts": FAILING})
        self.assertEqual(found, "their TAP summary does not count 0 failed tests")


# The cases of problems.
class LeftOutCases(unittest.TestCase):
    # What typescript_summaries.py says about the test files of the renderer when the choice left out the groups and
    # OTHER_GROUP, and only the summaries with these names exist. Hides the count of tests that it prints for each
    # summary, because a case asks for each combination of groups.
    def problems_with(self, tests, left_out, summaries):
        with tempfile.TemporaryDirectory() as summary_folder, contextlib.redirect_stdout(io.StringIO()):
            for name in summaries:
                pathlib.Path(summary_folder, f"{name}.tap").write_text(PASSED_SUMMARY, encoding=ENCODING)

            files = test_files([f"{RENDERER}/{test}" for test in tests])
            return problems(files, "".join(f"[{group}]" for group in (OTHER_GROUP, *left_out)), summary_folder)

    # Whichever groups the choice left out, it passes when each other folder has a summary, and names each one that has
    # none.
    def test_each_combination_of_left_out_groups(self):
        tests = [f"{folder}/First.test.ts" for folder in FOLDER_GROUPS]

        for choice in itertools.product((False, True), repeat=len(FOLDER_GROUPS)):
            left_out = [*itertools.compress(FOLDER_GROUPS.values(), choice)]

            with self.subTest(left_out=left_out):
                needed = [folder for folder, group in FOLDER_GROUPS.items() if group not in left_out]
                self.assertEqual([], self.problems_with(tests, left_out, [f"{folder}.ts" for folder in needed]))
                self.assertEqual(sorted(f"The tests *.test.ts in {RENDERER}/{folder}: no step left a TAP summary of "
                    "them" for folder in needed), self.problems_with(tests, left_out, []))

    # The component tests of a folder need a summary of their own.
    def test_each_kind_of_test_needs_a_summary(self):
        tests = ["UI/First.test.ts", "UI/Second.test.tsx"]
        self.assertEqual([], self.problems_with(tests, [], ["UI.ts", "UI.tsx"]))
        self.assertEqual([f"The tests *.test.tsx in {RENDERER}/UI: no step left a TAP summary of them"],
            self.problems_with(tests, [], ["UI.ts"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
