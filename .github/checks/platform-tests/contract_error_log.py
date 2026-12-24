# Contract tests of the error log that every driver of the desktop app reads.
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from driver.driver_error import DriverError
from driver.error_log import ENTRY_END, ErrorLog


# The error log in a folder of the test.
class ErrorLogTests(unittest.TestCase):
    # Chooses a file that does not exist yet.
    def setUp(self) -> None:
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory()), "errors.log")
        self.log = ErrorLog(self.path)

    # Adds the entries to the file.
    def add(self, *entries: str) -> None:
        with self.path.open("a", encoding="utf-8", newline="") as file:
            file.writelines(f"{entry}{ENTRY_END}" for entry in entries)

    # Only the entries after the mark count, each without the empty lines at its end, also in a file that is new.
    def test_the_new_entries_are_those_after_the_mark(self) -> None:
        self.log.mark()
        self.assertEqual((), self.log.new_entries())
        self.add("first\nwith a second line")
        self.assertEqual(("first\nwith a second line",), self.log.new_entries())
        self.log.mark()
        self.add("second", "third")
        self.assertEqual(("second", "third"), self.log.new_entries())

    # A fault: the system does not let the driver read the file. The read fails as every call of a driver does.
    def test_a_file_that_cannot_be_read_fails_as_a_driver_does(self) -> None:
        self.add("first")

        with (mock.patch.object(Path, "open", side_effect=PermissionError("denied")),
            self.assertRaisesRegex(DriverError, "could not be read: denied")):
            self.log.new_entries()
