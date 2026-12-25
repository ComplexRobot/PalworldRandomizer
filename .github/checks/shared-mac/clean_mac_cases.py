# The cases of the cleaning between two pull requests, on Linux in a home folder of its own.
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import files
from case_tools import runs


# The cleaning by clean_mac.py and its parts.
class CleaningCases(unittest.TestCase):
    # Runs clean_mac.py with the home and the temporary folder in the folder, and returns what it printed.
    def clean_mac(self, folder: Path) -> str:
        environment = {**os.environ, "HOME": str(folder / "home"), "TMPDIR": str(folder / "T")}
        ended = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("clean_mac.py"))], env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(0, ended.returncode, ended.stdout)
        return ended.stdout

    # The first cleaning notes the files that are there. The second one restores them, ends the process and deletes what
    # is new, except the packages of Cargo and the compiled crates.
    def test_only_the_crates_of_a_pull_request_stay(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name).resolve()
            home = folder / "home"
            settings = home / "Library/Preferences/com.example.app.plist"
            runtime = home / ".dotnet/dotnet"
            shell = home / ".gitconfig"
            known = {settings: "known", runtime: "runtime", home / ".dotnet/sdk/library": "library", shell: "git",
                home / "Library/WebKit/other/data": "web", home / ".cargo/bin/cargo": "cargo",
                folder / "T/other": "other"}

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
                home / "Library/Preferences/com.app.plist", home / ".cargo/config.toml", home / ".dotnet/sdk/new",
                folder / "T/leftover", home / "shared-mac/checkout/file", home / "shared-mac/temp/file"]
            crates = [home / ".cargo/registry/crate", home / "shared-mac/crates/name/crates.tar.zst"]

            for path in [*left, *crates]:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("left behind")

            subprocess.Popen(["setsid", "--fork", "sleep", "986"], stdin=subprocess.DEVNULL).wait()
            self.assertTrue(runs("sleep 986"))
            self.clean_mac(folder)
            self.assertFalse(runs("sleep 986"))
            self.assertEqual([], [path for path in left if path.exists()])
            self.assertEqual(known, {path: path.read_text() for path in known})
            self.assertEqual([], [path for path in crates if not path.exists()])
            self.assertEqual(Path("../../.cargo"), link.readlink())

    # A part of the folder cannot be deleted, and then a part of the copy cannot be read. The cleaning names the folder
    # each time.
    def test_a_folder_that_is_not_replaced_in_full_is_named(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name, "folder")
            folder.mkdir()

            with mock.patch.object(files.subprocess, "run"):
                self.assertEqual([folder], files.replace(folder, Path(name, "original")))

            self.assertEqual([folder], files.replace(folder, Path(name, "missing")))


if __name__ == "__main__":
    unittest.main()