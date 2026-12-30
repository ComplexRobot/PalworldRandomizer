# The cases of the settings of macOS outside the folder of the user, with stand-ins for sudo, sqlite3 and killall.
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import mac_settings

# What each stand-in does: sudo runs the command, sqlite3 prints the database, which is a text here, and killall notes
# the program that it ends.
PROGRAMS = {"sudo": 'exec "$@"', "sqlite3": 'cat "$1"', "killall": 'echo "$2" >> "$ENDED"'}


# The permissions and the settings of the local network before and after a test.
class MacSettingsCases(unittest.TestCase):
    # Gives each case a database of permissions and a file of settings, whose state is noted.
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name)
        self.permissions = folder / "TCC.db"
        self.network = folder / "network.plist"
        self.ended = folder / "ended.txt"
        self.noted = folder / "noted"
        self.permissions.write_text("camera|app|0|0")
        self.network.write_text("network")
        self.ended.touch()
        programs = folder / "bin"
        programs.mkdir()

        for name, script in PROGRAMS.items():
            (programs / name).write_text(f"#!/bin/sh\n{script}\n")
            (programs / name).chmod(0o755)

        for patch in (mock.patch.dict(os.environ, {"PATH": f"{programs}:{os.environ['PATH']}",
            "ENDED": str(self.ended)}),
            mock.patch.object(mac_settings, "READERS", {self.permissions: "tccd", self.network: "nehelper"})):
            patch.start()
            self.addCleanup(patch.stop)

        mac_settings.note(self.noted)

    # A test granted a permission. The cleaning takes it back and ends only the program that has read it.
    def test_a_permission_that_a_test_granted_is_taken_back(self) -> None:
        self.permissions.write_text("camera|app|0|2")
        self.assertEqual([], mac_settings.restore(self.noted))
        self.assertEqual(("camera|app|0|0", "tccd\n"), (self.permissions.read_text(), self.ended.read_text()))


if __name__ == "__main__":
    unittest.main()