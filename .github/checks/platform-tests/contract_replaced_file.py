# Contract tests of the reader of the files that the app replaces, with reads that fail. Only Windows refuses a read of
# such a file, so most of the tests make up the error, and one gets it from the system.
import io
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from typing import Any, TextIO
from unittest import mock

from desktop.kept_files import ENCODING
from desktop.replaced_file import read_replaced_file
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until
from driver.systems import WINDOWS
from fakes.fake_clock import FakeClock

STEP = "save the settings"
EXPECTED = "the saved text"
SAVED = "saved"
LIMIT_SECONDS = 2


# The reader in a wait.
class ReplacedFileTests(unittest.TestCase):
    # Writes the file.
    def setUp(self) -> None:
        self.clock = FakeClock()
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()), "Setup.json")
        self.path.write_text(SAVED, ENCODING)

    # Waits until the file holds the saved text.
    def wait_until_saved(self) -> str:
        return wait_until(self.clock, STEP, EXPECTED, lambda: read_replaced_file(self.path),
            lambda text: text == SAVED, LIMIT_SECONDS)

    # A read that the system refuses, or that finds no file, counts as a state that is not there yet, so the wait reads
    # again.
    def test_a_wait_reads_again_after_a_failed_read(self) -> None:
        for error in (PermissionError(), FileNotFoundError()):
            with self.subTest(error=error), mock.patch("builtins.open",
                side_effect=[error, io.StringIO(SAVED)]) as opened:
                self.assertEqual(SAVED, self.wait_until_saved())
                self.assertEqual(2, opened.call_count)

    # A refusal that lasts until the limit fails the step, which names the file and the refusal.
    def test_a_lasting_refusal_fails_the_step_and_is_named(self) -> None:
        with (mock.patch("builtins.open", side_effect=PermissionError("the reason")),
            self.assertRaises(StepFailure) as raised):
            self.wait_until_saved()

        self.assertEqual(f"{self.path} could not be read: the reason", raised.exception.observed)

    # The system refuses to read a file that another program shares with none, until that program closes it.
    @unittest.skipUnless(sys.platform == WINDOWS, "Only Windows lets a program share its file with none.")
    def test_a_wait_reads_a_held_file_once_it_is_free(self) -> None:
        from windows.win32 import held_file

        holder = self.enterContext(ExitStack())
        holder.enter_context(held_file(self.path))
        self.clock.act_at(1, holder.close)
        self.assertEqual(SAVED, self.wait_until_saved())
        self.assertGreaterEqual(self.clock.now(), 1)

    # The file can be removed while the reader has it open. Windows asks for the same right when the app replaces it.
    def test_the_reader_lets_another_program_remove_the_file(self) -> None:
        real_open = open

        # Opens the file as the reader asks, and removes it before the reader goes on.
        def open_and_remove(path: Path, **options: Any) -> TextIO:
            file = real_open(path, **options)
            self.addCleanup(file.close)
            path.unlink()
            return file

        with mock.patch("builtins.open", side_effect=open_and_remove):
            self.assertEqual(SAVED, read_replaced_file(self.path))
