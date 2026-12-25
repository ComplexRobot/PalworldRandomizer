# Live test of the first start of the published desktop app on Windows, where the system gives no file another name
# while a program such as a virus scanner holds it. live_desktop.py runs it.
import shutil
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

from desktop.desktop_test_case import DesktopTestCase
from desktop.dotnet_program import PROGRAM
from desktop.limits import START_SECONDS, WAIT_SECONDS
from driver.app_data import app_data_folder, program_folder
from driver.phases import APP_ANSWERED
from driver.session import Session
from driver.synchronizer import wait_until

# The seconds for which the test holds the new file, and those between two looks for it.
HOLD_SECONDS = 3
LOOK_SECONDS = 0.001

FILE = f"{PROGRAM}.exe"


# The file of the .NET program that the app writes at its first start.
class HeldProgramTests(DesktopTestCase):
    # Opens the file under the name that it has until it is complete, as soon as it exists. Python shares an open file
    # with others that read or write it, and with none that renames or removes it.
    def open_draft(self) -> BinaryIO:
        draft, = wait_until(self.clock, "find the new file", "one new file",
            lambda: list(program_folder().glob(f"*/{FILE}.*")), lambda drafts: len(drafts) == 1, START_SECONDS,
            pause_seconds=LOOK_SECONDS)
        return draft.open("rb")

    # A start of the app without its program, in which the test holds the new file.
    @contextmanager
    def held_start(self) -> Iterator[tuple[Session, BinaryIO]]:
        wait_until(self.clock, "remove the program", "no program",
            lambda: self.remove_folder(program_folder()) or program_folder().exists(), lambda exists: not exists,
            WAIT_SECONDS)

        with ThreadPoolExecutor() as finder:
            draft = finder.submit(self.open_draft)

            with self.session() as session, draft.result() as held:
                self.wait_for_ui(session)
                yield session, held

    # The app waits as long as another program holds the new file. It takes the file at once that another copy of the
    # app put into its place meanwhile.
    def test_a_first_start_waits_for_a_held_file_unless_another_copy_wrote_it(self) -> None:
        kept = app_data_folder() / FILE

        with self.held_start() as (session, held):
            session.waits.hold("hold the new file", "no .NET program", self.output,
                lambda output: APP_ANSWERED not in output, HOLD_SECONDS)
            held.close()
            self.wait_for_output(session, "let go of the new file", APP_ANSWERED, WAIT_SECONDS)
            program, = program_folder().glob(f"*/{FILE}")
            shutil.copy2(program, kept)

        with self.held_start() as (session, held):
            kept.replace(Path(held.name).with_name(FILE))
            self.wait_for_output(session, "take the file of another copy", APP_ANSWERED, WAIT_SECONDS)
