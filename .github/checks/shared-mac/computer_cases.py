# The cases of what happens on the computer: the limit of a test and its environment, the cleaning after it, and the
# steps of system_checks.py. They run on Linux with folders of their own in the place of the user's.
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import context
import processes
import test_head
from kind import Kind

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))

# A checkout's system_checks.py that notes the start of a step, prints its environment and starts a process that stays.
HANGING = """
import os, subprocess, time
from pathlib import Path
Path(os.environ["RUNNER_TEMP"], "system-checks.txt").write_text("started\\tHanging step\\n")
print(sorted(os.environ), flush=True)
subprocess.Popen(["sleep", "987"])
time.sleep(987)
"""


# Whether a process of this user runs with the command, a second after a kill took effect.
def runs(command: str) -> bool:
    time.sleep(1)
    return any(process.command == command for process in processes.running())


class LimitCases(unittest.TestCase):
    def test_a_hanging_test_ends_at_its_limit_with_its_processes(self) -> None:
        with (tempfile.TemporaryDirectory() as folder, mock.patch.object(context, "CHECKOUT", Path(folder, "checkout")),
            mock.patch.object(context, "TEMP", Path(folder, "temp")), mock.patch.object(context, "TEST_MINUTES", 0.05),
            mock.patch.dict(os.environ, {"GH_TOKEN": "secret", "ACTIONS_RUNTIME_TOKEN": "secret"}),
            mock.patch.object(test_head, "copy")):
            checks = context.CHECKOUT / test_head.CHECKS
            checks.parent.mkdir(parents=True)
            checks.write_text(HANGING)
            context.TEMP.mkdir()
            log = Path(folder, "log.txt")
            test = test_head.HeadTest(mock.Mock(), {"number": 1, "head": "head1", "below": [], "tests_run": 1}, log)

            with self.assertRaises(test_head.Stopped) as stopped:
                test._run_checks("desktop")

            self.assertIs(Kind.FAILED, stopped.exception.kind)
            self.assertEqual("Failed: Hanging step ran into the limit of 0.05 minutes", stopped.exception.description)
            self.assertFalse(runs("sleep 987"))
            self.assertIn("RUNNER_TEMP", log.read_text())
            self.assertNotIn("TOKEN", log.read_text())

    def test_a_pull_request_from_before_the_shared_mac_fails_with_the_cause(self) -> None:
        with (tempfile.TemporaryDirectory() as folder, mock.patch.object(context, "CHECKOUT", Path(folder)),
            mock.patch.object(test_head, "check_out")):
            test = test_head.HeadTest(mock.Mock(), {"number": 1, "head": "head1"}, Path(folder, "log.txt"))
            kind, description = test.run()

        self.assertIs(Kind.FAILED, kind)
        self.assertIn("needs the newest base branch", description)


class CleaningCases(unittest.TestCase):
    # Runs clean_mac.py with the home and the temporary folder in the folder, and returns what it printed.
    def clean_mac(self, folder: Path, action: str) -> str:
        environment = {**os.environ, "HOME": str(folder / "home"), "TMPDIR": str(folder / "T")}
        ended = subprocess.run([sys.executable, "-B", str(FOLDER / "clean_mac.py"), action], env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(0, ended.returncode, ended.stdout)
        return ended.stdout

    def test_nothing_of_a_pull_request_stays(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name).resolve()
            home = folder / "home"
            settings = home / "Library/Preferences/com.example.app.plist"
            runtime = home / ".dotnet/dotnet"
            shell = home / ".gitconfig"
            known = {settings: "known", runtime: "runtime", shell: "git", home / "Library/WebKit/other/data": "web",
                home / ".cargo/bin/cargo": "cargo", folder / "T/other": "other"}

            for path, text in known.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)

            self.clean_mac(folder, "note")
            settings.write_text("changed")
            runtime.unlink()
            shell.write_text("changed")
            left = [home / "Library/WebKit/com.app/data", home / "Library/Application Support/App/DotNet/file",
                home / "Library/Preferences/com.app.plist", home / ".cargo/config.toml", folder / "T/leftover",
                home / "shared-mac/checkout/file", home / "shared-mac/temp/file"]
            crate = home / ".cargo/registry/crate"

            for path in [*left, crate]:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("left behind")

            subprocess.Popen(["setsid", "--fork", "sleep", "986"], stdin=subprocess.DEVNULL).wait()
            self.assertTrue(runs("sleep 986"))
            self.clean_mac(folder, "clean")
            self.assertFalse(runs("sleep 986"))
            self.assertEqual([], [path for path in left if path.exists()])
            self.assertEqual(known, {path: path.read_text() for path in known})
            self.assertTrue(crate.exists())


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

    def test_steps_run_as_their_rules_say(self) -> None:
        failed, notes = self.run_steps(("First", "exit 1", {}), ("Needs all", "exit 0", {"needs_all": True}),
            ("Needs the first", "exit 0", {"needs": "First"}), ("Always", "exit 0", {}),
            ("Needs the one before", "exit 3", {"needs": "Always"}), ("Mac only", "exit 1", {"systems": ("macOS",)}),
            ("Other part", "exit 1", {"part": "platform"}))
        self.assertEqual(["First", "Needs the one before"], failed)
        self.assertEqual(["started\tFirst", "failed\tFirst", "started\tAlways", "passed\tAlways",
            "started\tNeeds the one before", "failed\tNeeds the one before"], notes)

    def test_a_step_hands_a_variable_to_a_later_one(self) -> None:
        failed, _ = self.run_steps(("Hand", 'echo "BASE_APP=some path" >> "$GITHUB_ENV"', {}),
            ("Use", 'test "${BASE_APP}" = "some path"', {}))
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()
