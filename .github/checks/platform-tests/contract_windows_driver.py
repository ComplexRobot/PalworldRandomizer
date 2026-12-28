# Contract tests of the Windows driver on real windows of the test process: what it says about a window that does not
# react, how it reads a window, the name of a process's program, whether a file is open and in which process, and the
# other window of the cases when it shows too late.
import ctypes
import os
import sys
import tempfile
import time
import unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.phases import UI_SHOWN
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.synchronizer import wait_until
from driver.systems import WINDOWS

AREA = Rectangle(100, 100, 300, 200)
LIMIT_SECONDS = 10

# The message and the command with which the menu of a window starts to move it with the keys.
SYSTEM_COMMAND = 0x0112
MOVE = 0xF010


# The Windows driver without the app.
@unittest.skipUnless(sys.platform == WINDOWS, "the windows of the tests are those of Windows")
class WindowsDriverTests(unittest.TestCase):
    # The signs of a frozen app name the time since its UI showed, the left button and whether Windows moves its window.
    def test_the_signs_of_a_frozen_app_tell_of_a_window_that_windows_moves(self) -> None:
        from windows.pop_up_window import PopUpWindow
        from windows.windows_app_process import WindowsAppProcess

        window = PopUpWindow(AREA)
        self.addCleanup(window.close)
        window.show()
        shown = f"{UI_SHOWN}{time.time_ns() // 1_000_000 - 5000}\n"
        process = mock.Mock(process_id=os.getpid(), output=lambda: shown)
        app = WindowsAppProcess(process, mock.Mock(), mock.Mock(), Clock())
        self.assertRegex(app.describe_freeze(), r"^The UI showed [5-9]\.\d seconds ago, and the left button is up\.\n"
            r"'': moving or sizing False, hung False, at Rectangle\(")

        ctypes.windll.user32.PostMessageW(wintypes.HWND(window.handle), SYSTEM_COMMAND, MOVE, 0)

        wait_until(Clock(), "move the window", "a window that Windows moves", app.describe_freeze,
            lambda signs: "moving or sizing True, hung False" in signs, LIMIT_SECONDS)

    # The driver tells the name of the program of a process, also when a link to the program started it, and fails for a
    # process that does not run.
    def test_a_process_has_the_name_of_its_program(self) -> None:
        from windows import win32

        self.assertEqual(Path(sys.executable).resolve().name.lower(), win32.program_name(os.getpid()).lower())

        with self.assertRaisesRegex(DriverError, "^OpenProcess failed: "):
            win32.program_name(0)

    # The driver tells a file that a process has open, also for reading alone, from one that none has.
    def test_a_file_is_open_until_its_process_closes_it(self) -> None:
        from windows import win32

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "held")
            path.touch()

            with path.open("rb"):
                self.assertTrue(win32.is_open(path))

            self.assertFalse(win32.is_open(path))

    # The system names the process that has a file open, and none once the file is closed.
    def test_the_process_that_has_a_file_open_is_found(self) -> None:
        from windows.file_holders import file_holders

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "held")
            path.touch()

            with path.open("rb"):
                self.assertEqual((os.getpid(),), file_holders(path))

            self.assertEqual((), file_holders(path))

    # The reader reads a window through UI Automation, with its place on the screen.
    def test_the_reader_reads_a_window(self) -> None:
        from windows import win32
        from windows.pop_up_window import PopUpWindow
        from windows.windows_control_reader import WindowsControlReader

        win32.use_physical_pixels()
        window = PopUpWindow(AREA)
        self.addCleanup(window.close)
        window.show()

        control = WindowsControlReader(lambda: window.handle).read_controls()

        self.assertEqual((Role.OTHER, AREA), (control.role, control.bounds))

    # A window takes the pointer where it lies over the others, and not beside its area.
    def test_a_window_takes_the_pointer_in_its_area_alone(self) -> None:
        from windows.pop_up_window import PopUpWindow
        from windows.windows_window_reader import WindowsWindowReader

        window = PopUpWindow(AREA)
        self.addCleanup(window.close)
        window.show()
        reader = WindowsWindowReader(lambda: window.handle)

        self.assertTrue(reader.takes_pointer_at(AREA.center))
        self.assertFalse(reader.takes_pointer_at(Point(AREA.left - 10, AREA.top)))

    # A fault: the other window does not show in time. It still closes, so that it covers no later case.
    def test_another_window_that_shows_too_late_is_closed(self) -> None:
        from windows.pop_up_window import PopUpWindow
        from windows.windows_other_window import WindowsOtherWindow

        other = WindowsOtherWindow()

        with (mock.patch.object(PopUpWindow, "show", side_effect=DriverError("not shown")),
            mock.patch.object(PopUpWindow, "close") as close):
            with self.assertRaisesRegex(DriverError, "not shown"):
                other.open_over(AREA)

            other.close()

        close.assert_called_once()
