# The cases of desktop_crates.sh, by which a head finds the crates that an earlier one compiled. They run on Linux in
# folders of their own, with a stand-in for gh.
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from case_tools import commit_all
from checks import CHECKS_FOLDER
from git import git

CRATE = f"{(CHECKS_FOLDER / 'CargoFolder.txt').read_text()}/release/deps/libserde.rlib"
LOCK = "PalworldRandomizer.Desktop/Cargo.lock"

# Prints RUN as the run that has the crates, and downloads ARTIFACT as its archive.
GH = """#!/bin/sh
if [ "$1" = api ]; then echo "$RUN"; else mkdir -p "$9"; cp "$ARTIFACT" "$9/crates.tar.zst"; fi
"""

# Runs the script of the arguments with Bash. GitHub reads no annotation from its output, so that the run shows no
# planted fault as one of the project.
RUN_QUIETLY = 'echo "::stop-commands::planted-case"; bash "$@"; echo "::planted-case::"'


# The crates of several checkouts, one after the other.
class CratesCases(unittest.TestCase):
    # Gives each case a Mac on which the first head compiled a crate and packed it.
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        program = self.folder / "bin/gh"
        program.parent.mkdir()
        program.write_text(GH)
        program.chmod(0o755)
        (self.folder / ".cargo/registry").mkdir(parents=True)
        first = self.check_out("first")
        (first / CRATE).parent.mkdir(parents=True)
        (first / CRATE).write_bytes(os.urandom(1_000_000))
        os.utime(first / CRATE, (1, 1_700_000_000))
        self.run_script(first, "pack")

    # A new checkout with the name and the content of the lock file.
    def check_out(self, name: str, lock: str = "lock") -> Path:
        checkout = self.folder / name
        (checkout / LOCK).parent.mkdir(parents=True)
        (checkout / LOCK).write_text(lock)
        git(checkout, "init", "--quiet")
        commit_all(checkout)
        return checkout

    # Runs the script in the checkout with the crates in the folder of the Mac, and returns its outputs.
    def run_script(self, checkout: Path, command: str, mac: str = "mac", **variables: str) -> str:
        outputs = checkout / "outputs.txt"
        outputs.touch()
        environment = {**os.environ, "HOME": str(self.folder), "PATH": f"{self.folder / 'bin'}:{os.environ['PATH']}",
            "GITHUB_OUTPUT": str(outputs), "GITHUB_REPOSITORY": "owner/repo", "RUN": "", **variables}
        subprocess.run(["bash", "-c", RUN_QUIETLY, "bash", str(CHECKS_FOLDER / "desktop_crates.sh"), command,
            str(self.folder / mac)], cwd=checkout, env=environment)
        return outputs.read_text()

    # The next head on the same Mac finds the crate with its time, by which Cargo knows it, and must still hand it over
    # to the other Macs. A head with another lock file finds nothing.
    def test_the_next_head_on_the_mac_finds_the_crates_of_the_same_lock_file(self) -> None:
        second = self.check_out("second")
        self.assertNotIn("crates-found", self.run_script(second, "download"))
        self.assertEqual(1_700_000_000, (second / CRATE).stat().st_mtime)
        other = self.check_out("other", "another lock")
        self.run_script(other, "download")
        self.assertFalse((other / CRATE).exists())

    # Another Mac gets the archive of a run, and has nothing left to hand over. A damaged one leaves no half of the
    # crates.
    def test_another_mac_gets_the_crates_of_a_run(self) -> None:
        archive = next((self.folder / "mac").glob("*/crates.tar.zst"))
        damaged = self.folder / "damaged"
        damaged.write_bytes(archive.read_bytes()[:500_000])

        for artifact, is_whole in ((archive, True), (damaged, False)):
            checkout = self.check_out(f"head with {artifact.name}")
            outputs = self.run_script(checkout, "download", f"mac of {artifact.name}", RUN="5", ARTIFACT=str(artifact))
            self.assertEqual((is_whole, is_whole), ("crates-found=yes" in outputs, (checkout / CRATE).exists()))


if __name__ == "__main__":
    unittest.main()