# The cases of the steps of system_checks.py, which the shared Mac and tests.yml run.
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from checks import CHECKS_FOLDER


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
            ("Needs the first", "exit 0", {"needs": ("First",)}), ("Always", "exit 0", {}),
            ("Needs the one before", "exit 3", {"needs": ("Always",)}), ("Mac only", "exit 1", {"systems": ("macOS",)}),
            ("Other part", "exit 1", {"part": "platform"}), ("Download", "exit 1", {"is_download": True}))
        self.assertEqual(["First", "Needs the one before", "Download"], failed)
        self.assertEqual(["started\tFirst", "failed\tFirst", "started\tAlways", "passed\tAlways",
            "started\tNeeds the one before", "failed\tNeeds the one before", "started\tDownload",
            "unavailable\tDownload"], notes)

    # A step that takes longer than its minutes ends and fails, and the next one runs.
    def test_a_step_that_hangs_fails(self) -> None:
        failed, notes = self.run_steps(("Hangs", "exec sleep 987", {"minutes": 0.005}), ("Next", "exit 0", {}))
        self.assertEqual(["Hangs"], failed)
        self.assertEqual(["started\tHangs", "failed\tHangs", "started\tNext", "passed\tNext"], notes)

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

    # A step reads what one before it wrote to GITHUB_ENV.
    def test_a_step_hands_a_variable_to_a_later_one(self) -> None:
        failed, _ = self.run_steps(("Hand", 'echo "BASE_APP=some path" >> "$GITHUB_ENV"', {}),
            ("Use", 'test "${BASE_APP}" = "some path"', {}))
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()