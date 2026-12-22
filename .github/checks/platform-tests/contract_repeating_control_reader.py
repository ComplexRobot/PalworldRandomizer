# Contract tests of RepeatingControlReader, which reads again when a control leaves the window during a read.
import sys
import unittest
from unittest import mock

from driver.control_left_error import ControlLeftError
from driver.driver_error import DriverError
from driver.repeating_control_reader import READS
from fakes.fake_control_reader import FakeControlReader
from fakes.leaving_control_reader import LeavingControlReader

READ = "read controls"


# The repeated read on fakes and, on Windows, on the system's own reader.
class RepeatingControlReaderTests(unittest.TestCase):
    # Builds the reader that answers once no control leaves.
    def setUp(self) -> None:
        self.events: list[str] = []
        self.reader = FakeControlReader(self.events)

    # A control leaves during every read but the last one allowed. That one returns the controls.
    def test_a_read_that_a_control_left_is_made_again(self) -> None:
        self.assertIs(self.reader.root, LeavingControlReader(self.reader, READS - 1).read_controls())
        self.assertEqual([READ], self.events)

    # A fault: a control leaves during every read allowed. The read fails and makes no further one.
    def test_a_control_that_leaves_during_every_read_fails_the_read(self) -> None:
        with self.assertRaises(ControlLeftError):
            LeavingControlReader(self.reader, READS).read_controls()

        self.assertEqual([], self.events)

    # A fault: the read fails for another reason. It fails at once.
    def test_another_failure_is_not_read_again(self) -> None:
        self.reader.error = DriverError("no window")

        with self.assertRaisesRegex(DriverError, "no window"):
            LeavingControlReader(self.reader, 0).read_controls()

        self.assertEqual([READ], self.events)

    # A fault: every call of UI Automation fails. The Windows reader reads as often as for a control that left, and its
    # failure names the call.
    @unittest.skipUnless(sys.platform == "win32", "UI Automation is part of Windows")
    def test_a_failed_call_of_ui_automation_is_read_again(self) -> None:
        from windows.com_error import ComError
        from windows.com_object import ComObject
        from windows.windows_control_reader import WindowsControlReader

        handles = mock.Mock(return_value=0)
        reader = WindowsControlReader(handles)

        with (mock.patch.object(ComObject, "call", side_effect=ComError("GetElement failed")),
            self.assertRaisesRegex(ControlLeftError, "GetElement failed")):
            reader.read_controls()

        self.assertEqual(READS, handles.call_count)
