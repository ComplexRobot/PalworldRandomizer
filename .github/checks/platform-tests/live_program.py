# Live tests of the .NET program that the published desktop app writes into its data folder. live_desktop.py runs them.
import os
import shutil
import subprocess
import sys
from pathlib import Path

from desktop.desktop_test_case import DesktopTestCase
from desktop.dotnet_program import PROGRAM
from desktop.limits import START_SECONDS, WAIT_SECONDS
from driver.app_data import program_folder
from driver.synchronizer import wait_until
from driver.systems import WINDOWS

# What the page tells the program about .NET when the app installed none.
NO_DOTNET = {"PALWORLD_RANDOMIZER_DOTNET": '{"Used":null,"Unneeded":[]}'}

# The seconds after the end of a program after which provjobd.exe no longer opens its file. In a trial it opened each
# file within 0.52 seconds after it looked at the running programs.
OPEN_SECONDS = 1


# The file of the .NET program.
class ProgramTests(DesktopTestCase):
    # The one program in the folder for programs, which holds nothing else, after a start of the app.
    def started_program(self, step: str) -> Path:
        self.check_start(step, WAIT_SECONDS)
        program, = (path for path in program_folder().rglob("*") if path.is_file())
        self.assertTrue(program.name.startswith(PROGRAM))
        return program

    # Waits until no process has the file of the ended program open. On the Windows machines of GitHub, their own
    # process provjobd.exe looks at the running programs every ten seconds and opens files of theirs, each for up to 2.3
    # seconds, also when the program ends meanwhile. On Windows the app removes no file that a process has open.
    def wait_until_closed(self, program: Path) -> None:
        if sys.platform == WINDOWS:
            from windows import win32

            self.clock.sleep(OPEN_SECONDS)
            wait_until(self.clock, "end the older program", f"no process that has {program} open",
                lambda: win32.is_open(program), lambda opened: not opened, WAIT_SECONDS)

    # A start with a program that the system cannot start removes its file.
    def test_a_start_removes_a_damaged_program(self) -> None:
        program = self.started_program("start the whole program")
        self.remove_program()
        program.parent.mkdir(parents=True)
        program.touch()

        with self.session() as session:
            session.waits.expect_error("os error")
            session.waits.wait_for_expected_errors("start with an empty program", START_SECONDS)
            self.assertFalse(program.exists())

    # A start without the program writes it, and the next start leaves the file alone. The program of another version
    # keeps its file while it runs, which the error log tells, and a later start removes that.
    def test_a_start_writes_a_missing_program_and_removes_an_older_one(self) -> None:
        self.remove_program()
        program = self.started_program("write the program")
        written = program.stat().st_mtime_ns
        self.assertEqual(program, self.started_program("start the present program"))
        self.assertEqual(written, program.stat().st_mtime_ns)
        older = program_folder() / "older" / program.name
        older.parent.mkdir()
        shutil.copy2(program, older)

        with subprocess.Popen([older], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            env={**os.environ, **NO_DOTNET}) as running:
            self.assertEqual(b"Ready", running.stdout.readline().strip())

            with self.session() as session:
                session.waits.expect_error(str(Path("older", program.name)))
                self.wait_for_start(session, "start beside the older program", WAIT_SECONDS)
                session.waits.wait_for_expected_errors("keep the older program", WAIT_SECONDS)

            self.assertTrue(older.exists())

        self.wait_until_closed(older)

        with self.session() as session:
            self.wait_for_start(session, "start after the older program", WAIT_SECONDS)
            session.waits.wait_until("remove the older program", f"no folder {older.parent}", older.parent.exists,
                lambda exists: not exists, WAIT_SECONDS)
