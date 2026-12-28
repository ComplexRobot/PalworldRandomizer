# The cases of the steps of system_checks.py, which the shared Mac and tests.yml run.
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Iterator
from pathlib import Path
from unittest import mock

import checkout
from checks import BROWSER_CHECKOUT, CHECKS_FOLDER
from git import git

# checks.py puts the folder of this module on the path.
from app_changes import changes_app


# Works in a new repo whose newest commit adds a file at the path to its parent.
@contextlib.contextmanager
def changed_repo(path: str) -> Iterator[None]:
    with tempfile.TemporaryDirectory() as name, contextlib.chdir(name):
        folder = Path(name)
        git(folder, "init", "--quiet")
        git(folder, *checkout.AUTHOR, "commit", "--quiet", "--allow-empty", "-m", "base")
        changed = folder / path
        changed.parent.mkdir(parents=True, exist_ok=True)
        changed.write_text("changed")
        git(folder, "add", path)
        git(folder, *checkout.AUTHOR, "commit", "--quiet", "-m", "head")
        yield


# The rules by which system_checks.py runs its steps.
class StepCases(unittest.TestCase):
    # Runs the part of the steps, whose names tell what each does, and returns the names that failed and the notes.
    def run_steps(self, *planted: tuple[str, str, dict]) -> tuple[list[str], list[str]]:
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"RUNNER_TEMP": folder}):
            sys.modules.pop("system_checks", None)
            import system_checks

            steps = [system_checks.Step(name, ["bash", "-c", script], **fields) for name, script, fields in planted]
            notes = io.StringIO()

            with (mock.patch.object(system_checks, "steps", lambda _: steps),
                contextlib.redirect_stdout(io.StringIO())):
                failed = system_checks.run_part("Linux", "desktop", notes)

            return failed, notes.getvalue().splitlines()

    # A step runs or not by its system, its part and the steps that it needs, and the notes say how each one ended.
    def test_steps_run_as_their_rules_say(self) -> None:
        failed, notes = self.run_steps(("First", "exit 1", {}), ("Needs all", "exit 0", {"needs_all": True}),
            ("Needs the first", "exit 0", {"needs": "First"}), ("Always", "exit 0", {}),
            ("Needs the one before", "exit 3", {"needs": "Always"}), ("Mac only", "exit 1", {"systems": ("macOS",)}),
            ("Other part", "exit 1", {"part": "platform"}), ("Download", "exit 1", {"is_download": True}))
        self.assertEqual(["First", "Needs the one before", "Download"], failed)
        self.assertEqual(["started\tFirst", "failed\tFirst", "started\tAlways", "passed\tAlways",
            "started\tNeeds the one before", "failed\tNeeds the one before", "started\tDownload",
            "unavailable\tDownload"], notes)

    # A run without any step fails, and names the part and the system.
    def test_a_part_or_a_system_without_a_step_fails(self) -> None:
        for system, part in (("macOS", "unknown"), ("Mac", "desktop")):
            with tempfile.TemporaryDirectory() as folder:
                ended = subprocess.run([sys.executable, "-B", str(CHECKS_FOLDER / "system_checks.py"), system, part],
                    env={**os.environ, "RUNNER_TEMP": folder}, capture_output=True, text=True)

            self.assertEqual(1, ended.returncode)
            self.assertIn(f"No step belongs to the part {part} on {system}.", ended.stdout)

    # A step with a window manager runs in the session of it, for which a script of the case stands, and another step
    # runs without a session.
    def test_a_step_runs_in_the_session_of_its_window_manager(self) -> None:
        with tempfile.TemporaryDirectory() as folder, contextlib.chdir(folder):
            session = Path(".github/checks/platform-tests/linux_session.sh")
            session.parent.mkdir(parents=True)
            session.write_text('export SESSION="$1"\nshift\n"$@"\n')
            failed, _ = self.run_steps(("Mutter", 'test "$SESSION" = mutter', {"session": "mutter"}),
                ("xfwm4", 'test "$SESSION" = xfwm4', {"session": "xfwm4"}), ("None", 'test -z "$SESSION"', {}))

        self.assertEqual([], failed)

    # The shared cases in Safari run in the checkout that BROWSER_CHECKOUT names, and else in the working folder. An
    # empty script stands for them, which only that folder holds.
    def test_the_cases_in_safari_run_in_the_checkout_of_the_browser_app(self) -> None:
        for variables, expected in (({}, "."), ({BROWSER_CHECKOUT: "app"}, "app")):
            with (self.subTest(expected=expected), tempfile.TemporaryDirectory() as folder, contextlib.chdir(folder),
                mock.patch.dict(os.environ, {"RUNNER_TEMP": folder, **variables})):
                script = Path(expected, ".github/checks/platform-tests/browser_cases.py")
                script.parent.mkdir(parents=True)
                script.write_text("")
                sys.modules.pop("system_checks", None)
                import system_checks

                safari = next(step for step in system_checks.steps("macOS") if step.name == "Shared cases in Safari")
                self.assertEqual(0, system_checks.run(safari, "macOS"))

    # A step that needs a change of the app runs after one of a file that the app or the comparison may use, and is left
    # out after one of a workflow, a document, a test or the browser version.
    def test_a_step_that_needs_a_change_of_the_app_runs_only_after_one(self) -> None:
        for path, expected in (("PalworldRandomizer.Core/File.cs", ["Speed"]), ("NewFolder/File.txt", ["Speed"]),
            (".github/checks/desktop_speed.py", ["Speed"]), (".github/checks/start_speed.py", ["Speed"]),
            (".github/workflows/tests.yml", []), ("README.md", []),
            ("PalworldRandomizer.DomRenderer/UI/App.test.tsx", []), ("PalworldRandomizer.Browser/Program.cs", [])):
            with self.subTest(path=path), changed_repo(path):
                failed, _ = self.run_steps(("Speed", "exit 1", {"needs_app_change": True}))
                self.assertEqual(expected, failed)

    # The start of the browser app is compared after a change of a file that this app or the comparison may use, and not
    # after one of a workflow, a document, a test or the desktop version.
    def test_the_browser_app_is_compared_only_after_a_change_of_it(self) -> None:
        for path, expected in (("PalworldRandomizer.Core/File.cs", True), ("PalworldRandomizer.Browser/File.cs", True),
            ("NewFolder/File.txt", True), (".github/checks/browser_speed.py", True),
            (".github/checks/start_speed.py", True), (".github/checks/desktop_speed.py", False),
            (".github/workflows/tests.yml", False), ("README.md", False),
            ("PalworldRandomizer.DomRenderer/UI/App.test.tsx", False), ("PalworldRandomizer.Desktop/main.rs", False),
            ("PalworldRandomizer.DomRenderer/Tauri/Host.ts", False)):
            with self.subTest(path=path), changed_repo(path):
                self.assertEqual(expected, changes_app("browser"))

    # A step reads what one before it wrote to GITHUB_ENV.
    def test_a_step_hands_a_variable_to_a_later_one(self) -> None:
        failed, _ = self.run_steps(("Hand", 'echo "BASE_APP=some path" >> "$GITHUB_ENV"', {}),
            ("Use", 'test "${BASE_APP}" = "some path"', {}))
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()