# Usage: python -B .github/checks/typescript_summaries_cases.py, with Node.js on the PATH.
# Has the test runner of Node.js write the TAP summaries of test files that this script plants in a temporary folder,
# and tests what typescript_summaries.py says about them and about folders without a summary.
import pathlib
import subprocess
import tempfile
import unittest

from file_kinds import CHECKS, RENDERER
from text_files import ENCODING
from typescript_summaries import problem, problems, test_files

# A test file with a test, one with none and one whose test fails.
FULL = 'import { test } from "node:test";\ntest("passes", () => {});'
EMPTY = "export {};"
FAILING = 'import { test } from "node:test";\ntest("fails", () => { throw new Error("planted"); });'

# The end of the TAP summary of one passed test.
PASSED_SUMMARY = "# tests 1\n# fail 0\n"


# What typescript_summaries.py says about the summary of the test files, which come as their paths and texts.
def problem_with(files):
    with tempfile.TemporaryDirectory() as folder:
        for file, text in files.items():
            path = pathlib.Path(folder, file)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding=ENCODING)

        summary = pathlib.Path(folder, "UI.tap")

        with open(summary, "wb") as output:
            subprocess.run(["node", "--test", "--test-reporter=tap", *files], cwd=folder,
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

    # A test that carries the name of a test file is a test.
    def test_test_with_the_name_of_a_file(self):
        self.assertIsNone(problem_with({"UI/First.test.ts": FULL.replace("passes", "First.test.ts")}))

    # A failed test is a problem.
    def test_failed_test(self):
        found = problem_with({"UI/First.test.ts": FULL, "UI/Second.test.ts": FAILING})
        self.assertEqual(found, "their TAP summary does not count 0 failed tests")


# The cases of problems.
class FolderCases(unittest.TestCase):
    # What typescript_summaries.py says about the test files when only the summaries with these names exist.
    def problems_with(self, tests, summaries):
        with tempfile.TemporaryDirectory() as summary_folder:
            for name in summaries:
                pathlib.Path(summary_folder, f"{name}.tap").write_text(PASSED_SUMMARY, encoding=ENCODING)

            return problems(test_files(tests), summary_folder)

    # The folder of the lint rules and each folder of the checks need a summary. The other folders of the renderer have
    # another runner.
    def test_each_folder_needs_a_summary(self):
        tests = [f"{RENDERER}/Lint/Tests/First.test.ts", f"{RENDERER}/UI/First.test.ts",
            f"{CHECKS}/report/First.test.ts"]
        summaries = ["Lint.ts", "report.ts"]
        folders = [f"{RENDERER}/Lint", f"{CHECKS}/report"]
        self.assertEqual([], self.problems_with(tests, summaries))

        for missing, folder in zip(summaries, folders):
            with self.subTest(missing=missing):
                self.assertEqual([f"The tests in {folder}: no step left a TAP summary of them"],
                    self.problems_with(tests, [name for name in summaries if name != missing]))

    # No step runs a component test in these folders, also when the other tests there ran.
    def test_a_component_test_is_a_problem(self):
        for folder, name in ((f"{RENDERER}/Lint", "Lint"), (f"{CHECKS}/report", "report")):
            with self.subTest(folder=folder):
                self.assertEqual(
                    [f"The tests in {folder}: no step runs these component tests: {name}/Page.test.tsx"],
                    self.problems_with([f"{folder}/First.test.ts", f"{folder}/Page.test.tsx"], [f"{name}.ts"]))

    # No step runs a test file outside a folder, also when a folder has its name.
    def test_a_test_file_in_no_folder_is_a_problem(self):
        self.assertEqual([f"The tests in {CHECKS}: no step left a TAP summary of them"],
            self.problems_with([f"{CHECKS}/report.test.ts", f"{CHECKS}/report/First.test.ts"], ["report.ts"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
