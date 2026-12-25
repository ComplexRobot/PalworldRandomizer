# The cases of what happens on the computer: the limit of a test and its environment, the cleaning after it, and the
# steps of system_checks.py. They run on Linux with folders of their own in the place of the user's.
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from unittest import mock

import checkout
import context
import processes
import test_head
from checkout import Conflict
from mark import Mark
from pull_request import PullRequest
from status import Status
from tests_state import TestsState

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
    return any(processes.command(process) == command for process in processes.running())


# Pull request 1, whose head the Mac of run 5 tests.
TESTED = PullRequest(1, "head1", "main", 7, TestsState.GREEN, 0,
    Status("pending", "", "https://x/runs/5", Mark.TESTING, 0))


# The test of one head by test_head.py, with folders of its own in the place of those of the Mac.
class HeadCases(unittest.TestCase):
    # Gives each case a checkout with a system_checks.py that passes, and a test with a stand-in for GitHub.
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.hub = mock.Mock(pull_requests=lambda: [TESTED])
        checks = self.folder / "checkout" / test_head.CHECKS
        checks.parent.mkdir(parents=True)
        checks.write_text("")

        for patch in (mock.patch.object(context, "CHECKOUT", self.folder / "checkout"),
            mock.patch.object(context, "TEMP", self.folder / "temp"), mock.patch.object(test_head, "copy"),
            mock.patch.object(test_head, "RETRY_SECONDS", 0), mock.patch.object(test_head, "check_out")):
            patch.start()
            self.addCleanup(patch.stop)

    # The mark and the description of the result, with the limit in minutes.
    def result(self, minutes: float = 10) -> tuple[Mark, str]:
        with mock.patch.object(context, "TEST_MINUTES", minutes):
            log = self.folder / "log.txt"
            log.touch()
            return test_head.HeadTest(self.hub, TESTED, log).run()

    # Lets the checkout's system_checks.py be the script.
    def write_checks(self, script: str) -> None:
        (self.folder / "checkout" / test_head.CHECKS).write_text(script)

    # The limit ends the test and the process that it started. The test sees no token.
    def test_a_hanging_test_ends_at_its_limit_with_its_processes(self) -> None:
        self.write_checks(HANGING)

        with mock.patch.dict(os.environ, {"GH_TOKEN": "secret", "ACTIONS_RUNTIME_TOKEN": "secret"}):
            mark, description = self.result(0.05)

        self.assertEqual((Mark.FAILED, "Failed: Hanging step ran into the limit of 0.05 minutes"), (mark, description))
        self.assertFalse(runs("sleep 987"))
        log = (self.folder / "log.txt").read_text()
        self.assertIn("RUNNER_TEMP", log)
        self.assertNotIn("TOKEN", log)

    # The Tests run ends without a publication, so the head is incomplete and nothing is downloaded.
    def test_the_wait_for_the_browser_publication_ends_with_the_tests_run(self) -> None:
        self.hub.artifact.return_value = None
        self.hub.has_ended.side_effect = [False, False, True]
        mark, description = self.result()
        self.assertIs(Mark.INCOMPLETE, mark)
        self.assertIn("browser-publication", description)
        self.hub.download.assert_not_called()

    # The publication is there at the second look, and the head passes.
    def test_a_publication_that_comes_late_is_used(self) -> None:
        self.hub.artifact.side_effect = [None, 5]
        self.hub.has_ended.return_value = False
        self.assertIs(Mark.PASSED, self.result()[0])

    # The look or the download takes 30 of the 45 minutes, and the head passes. When it takes nearly all of them, the
    # head gets no result.
    def test_a_publication_that_comes_too_late_never_turns_the_head_red(self) -> None:
        self.write_checks("import sys, time; time.sleep(5 if sys.argv[2] == 'platform' else 0)")
        self.hub.has_ended.return_value = False

        for minutes, expected in ((30, Mark.PASSED), (44.99, Mark.LOST)):
            for slow in (self.hub.artifact, self.hub.download):
                with self.subTest(minutes=minutes), self.clock() as clock:
                    slow.side_effect = lambda *_: clock.append(minutes * 60) or 5
                    self.assertIs(expected, self.result(45)[0])
                    slow.side_effect = None
                    test_head.context.TEMP.rmdir()

    # The checkout takes 42 of the 45 minutes. A publication that is there gets used, and one that is missing is not
    # waited for.
    def test_a_head_with_slow_tests_does_not_wait_for_the_publication(self) -> None:
        self.hub.has_ended.return_value = False

        for answers, expected in (([5], Mark.PASSED), ([None, 5], Mark.LOST)):
            with (self.subTest(answers=answers), self.clock() as clock,
                mock.patch.object(test_head, "RETRY_SECONDS", 0.5)):
                test_head.check_out.side_effect = lambda *_: clock.append(42 * 60)
                self.hub.artifact.side_effect = answers
                self.assertIs(expected, self.result(45)[0])
                test_head.context.TEMP.rmdir()

    # The desktop part fails. The platform part runs only when the publication is there at the first look.
    def test_a_head_that_failed_on_the_mac_does_not_wait_for_the_publication(self) -> None:
        self.write_checks("import os, sys; open(os.path.join(os.environ['RUNNER_TEMP'], 'system-checks.txt'), 'a')"
            ".write(f'failed\\t{sys.argv[2]}\\n'); sys.exit(1)")
        self.hub.has_ended.return_value = False

        for publication, failed in ((None, "desktop"), (5, "desktop, platform")):
            with self.subTest(publication=publication), self.clock() as clock:
                self.hub.artifact.reset_mock()
                self.hub.artifact.side_effect = lambda *_: clock.append(1200) or publication
                self.assertEqual((Mark.FAILED, f"Failed: {failed}"), self.result(45))
                self.hub.artifact.assert_called_once()
                shutil.rmtree(test_head.context.TEMP)

    # Another test of the head is red. A publication that is there gets used, and one that is missing is not waited for.
    def test_a_head_that_failed_elsewhere_does_not_wait_for_the_publication(self) -> None:
        self.hub.has_ended.return_value = False
        self.hub.pull_requests = lambda: [replace(TESTED, tests=TestsState.RED)]

        for publication, expected in ((None, Mark.LOST), (5, Mark.PASSED)):
            with self.subTest(publication=publication), mock.patch.object(test_head, "LOOK_SECONDS", 0):
                self.hub.artifact.side_effect = [publication]
                self.assertIs(expected, self.result()[0])
                test_head.context.TEMP.rmdir()

    # Lets the clock of the test run ahead by the seconds that the case adds to the list.
    @contextlib.contextmanager
    def clock(self) -> Iterator[list[float]]:
        real = time.monotonic
        ahead: list[float] = []

        with mock.patch.object(time, "monotonic", side_effect=lambda: real() + sum(ahead)):
            yield ahead

    # Git fails at the checkout, and then GitHub at a look at the Tests run. Neither counts as a failure of the head.
    def test_a_fault_outside_the_tests_is_no_result(self) -> None:
        failure = subprocess.CalledProcessError(128, "git")
        test_head.check_out.side_effect = failure
        self.assertIs(Mark.LOST, self.result()[0])
        test_head.check_out.side_effect = None
        self.hub.has_ended.side_effect = failure
        self.assertIs(Mark.LOST, self.result()[0])

    # A failed step fails the head. After a failed download the head gets no result.
    def test_a_failed_step_counts_and_a_failed_download_does_not(self) -> None:
        self.hub.artifact.return_value = None

        for notes, expected in (("failed\\tPublish\\n", (Mark.FAILED, "Failed: Publish")),
            ("unavailable\\tPackages\\nfailed\\tDriver\\n",
            (Mark.LOST, "PyPI did not give the packages of the tests"))):
            self.write_checks("import os, sys; open(os.path.join(os.environ['RUNNER_TEMP'], 'system-checks.txt'), 'w')"
                f".write('{notes}'); sys.exit(1)")
            self.assertEqual(expected, self.result())
            test_head.context.TEMP.joinpath("system-checks.txt").unlink()
            test_head.context.TEMP.rmdir()

    # A head that conflicts and one without system_checks.py are incomplete, and the description says why.
    def test_a_conflict_and_a_missing_script_say_so_and_are_no_failure(self) -> None:
        test_head.check_out.side_effect = Conflict
        self.assertEqual((Mark.INCOMPLETE, "Not tested: conflicts with the newest main. Merge that and push"),
            self.result())
        test_head.check_out.side_effect = None
        (self.folder / "checkout" / test_head.CHECKS).unlink()
        mark, description = self.result()
        self.assertIs(Mark.INCOMPLETE, mark)
        self.assertIn("system_checks.py is missing", description)

    # The status of the head was written anew during the test, which ends without a result.
    def test_a_test_ends_when_the_head_was_taken_back(self) -> None:
        self.write_checks("import time; time.sleep(60)")
        self.hub.pull_requests = lambda: [replace(TESTED, status=replace(TESTED.status, written=9))]

        with mock.patch.object(test_head, "LOOK_SECONDS", 0):
            self.assertIs(Mark.LOST, self.result()[0])


# The merge of a head into the newest commit of its base, in a repo of its own.
class MergeCases(unittest.TestCase):
    # Commits the text as the one file of the repo, on the parent or on the newest commit.
    def commit(self, text: str, parent: str = "HEAD") -> str:
        if parent != "HEAD":
            checkout.git(self.folder, "checkout", "--quiet", parent)

        (self.folder / "file.txt").write_text(text)
        checkout.git(self.folder, "add", "file.txt")
        checkout.git(self.folder, *checkout.AUTHOR, "commit", "--quiet", "-m", "text")
        return checkout.git(self.folder, "rev-parse", "HEAD")

    # Gives each case an empty repo.
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        checkout.git(self.folder, "init", "--quiet")

    # The merge holds both changes and has both commits as its parents. A conflict raises Conflict, and an unknown
    # commit another error.
    def test_the_head_is_merged_into_the_newest_base_and_a_conflict_is_told(self) -> None:
        start = self.commit("1\n2\n3\n4\n5\n6\n")
        head = self.commit("one\n2\n3\n4\n5\n6\n")
        base = self.commit("1\n2\n3\n4\n5\nsix\n", start)
        checkout.merge(head, base, self.folder)
        self.assertEqual("one\n2\n3\n4\n5\nsix\n", (self.folder / "file.txt").read_text())
        self.assertEqual(f"{base} {head}", checkout.git(self.folder, "log", "-1", "--format=%P"))
        other = self.commit("uno\n2\n3\n4\n5\n6\n", start)

        with self.assertRaises(checkout.Conflict):
            checkout.merge(head, other, self.folder)

        with self.assertRaises(subprocess.CalledProcessError):
            checkout.merge("0" * 40, base, self.folder)

    # The heads below landed as new commits. The change of the head and the later one of the base both stay.
    def test_a_head_is_merged_after_those_that_it_contains_landed_as_new_commits(self) -> None:
        head, landed = self.land_below()
        base = self.commit("second\n2\n3\n4\n5\nsix\n", landed)
        checkout.merge(head, base, self.folder)
        self.assertEqual("last\n2\n3\n4\n5\nsix\n", (self.folder / "file.txt").read_text())
        self.assertEqual(f"{base} {head}", checkout.git(self.folder, "log", "-1", "--format=%P"))

    # After the others landed, the base changed the line that the head changes too.
    def test_a_change_after_the_landed_ones_still_conflicts(self) -> None:
        head, landed = self.land_below()
        base = self.commit("other\n2\n3\n4\n5\n6\n", landed)

        with self.assertRaises(checkout.Conflict):
            checkout.merge(head, base, self.folder)

    # Stacks three heads, lands the first, merges that commit into the third, and lands the second. Returns the third
    # head and the commit that landed last.
    def land_below(self) -> tuple[str, str]:
        start = self.commit("1\n2\n3\n4\n5\n6\n")
        self.commit("one\n2\n3\n4\n5\n6\n")
        self.commit("first\n2\n3\n4\n5\n6\n")
        second = self.commit("second\n2\n3\n4\n5\n6\n")
        first_landed = self.commit("first\n2\n3\n4\n5\n6\n", start)
        checkout.git(self.folder, "checkout", "--quiet", second)
        checkout.git(self.folder, *checkout.AUTHOR, "merge", "--quiet", "--strategy=ours", "--no-edit", first_landed)
        head = self.commit("last\n2\n3\n4\n5\n6\n")
        return head, self.commit("second\n2\n3\n4\n5\n6\n", first_landed)


# The cleaning by clean_mac.py, in a home folder of its own.
class CleaningCases(unittest.TestCase):
    # Runs clean_mac.py with the home and the temporary folder in the folder, and returns what it printed.
    def clean_mac(self, folder: Path) -> str:
        environment = {**os.environ, "HOME": str(folder / "home"), "TMPDIR": str(folder / "T")}
        ended = subprocess.run([sys.executable, "-B", str(FOLDER / "clean_mac.py")], env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(0, ended.returncode, ended.stdout)
        return ended.stdout

    # The first cleaning notes the files that are there. The second one restores them, ends the process and deletes what
    # is new, except the crate.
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

            # The container of Safari holds such links, which lead nowhere from the folder of the copies.
            link = home / "Library/Safari/Desktop"
            link.parent.mkdir()
            link.symlink_to("../../.cargo")
            self.clean_mac(folder)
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
            self.clean_mac(folder)
            self.assertFalse(runs("sleep 986"))
            self.assertEqual([], [path for path in left if path.exists()])
            self.assertEqual(known, {path: path.read_text() for path in known})
            self.assertTrue(crate.exists())
            self.assertEqual(Path("../../.cargo"), link.readlink())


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
                ended = subprocess.run([sys.executable, "-B", str(FOLDER.parent / "system_checks.py"), system, part],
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

    # A step that needs a change of the app runs after one of a file that the app or the comparison may use, and is left
    # out after one of a workflow, a document, a test or the browser version.
    def test_a_step_that_needs_a_change_of_the_app_runs_only_after_one(self) -> None:
        for path, expected in (("PalworldRandomizer.Core/File.cs", ["Speed"]), ("NewFolder/File.txt", ["Speed"]),
            (".github/checks/desktop_speed.py", ["Speed"]), (".github/workflows/tests.yml", []), ("README.md", []),
            ("PalworldRandomizer.DomRenderer/UI/App.test.tsx", []), ("PalworldRandomizer.Browser/Program.cs", [])):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as name, contextlib.chdir(name):
                folder = Path(name)
                checkout.git(folder, "init", "--quiet")
                checkout.git(folder, *checkout.AUTHOR, "commit", "--quiet", "--allow-empty", "-m", "base")
                changed = folder / path
                changed.parent.mkdir(parents=True, exist_ok=True)
                changed.write_text("changed")
                checkout.git(folder, "add", path)
                checkout.git(folder, *checkout.AUTHOR, "commit", "--quiet", "-m", "head")
                failed, _ = self.run_steps(("Speed", "exit 1", {"needs_app_change": True}))
                self.assertEqual(expected, failed)

    # A step reads what one before it wrote to GITHUB_ENV.
    def test_a_step_hands_a_variable_to_a_later_one(self) -> None:
        failed, _ = self.run_steps(("Hand", 'echo "BASE_APP=some path" >> "$GITHUB_ENV"', {}),
            ("Use", 'test "${BASE_APP}" = "some path"', {}))
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()
