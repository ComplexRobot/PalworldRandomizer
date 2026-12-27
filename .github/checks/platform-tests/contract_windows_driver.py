# Contract tests of the Windows driver on real windows of the test process: what it says about a window that does not
# react, how it reads a window, whether a file is open, and the other window of the cases when it shows too late. And
# those of what it does when Windows loses a move of the pointer or a request for the foreground, on stand-ins for the
# calls of the system.
import ctypes
import os
import sys
import tempfile
import time
import unittest
from ctypes import wintypes
from math import inf
from pathlib import Path
from unittest import mock

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.phases import UI_SHOWN
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until
from driver.systems import WINDOWS
from fakes.fake_clock import FakeClock

AREA = Rectangle(100, 100, 300, 200)
LIMIT_SECONDS = 10

# The message and the command with which the menu of a window starts to move it with the keys.
SYSTEM_COMMAND = 0x0112
MOVE = 0xF010

# Where the pointer is before a move, and the point to which it goes.
START = (495, 61)
TARGET = (490, 56)

# The handle of the app's window, and that of the window that has the foreground before it.
APP_WINDOW = 7
OTHER_WINDOW = 8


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

    # The driver tells a file that a process has open, also for reading alone, from one that none has.
    def test_a_file_is_open_until_its_process_closes_it(self) -> None:
        from windows import win32

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "held")
            path.touch()

            with path.open("rb"):
                self.assertTrue(win32.is_open(path))

            self.assertFalse(win32.is_open(path))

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


# The Windows driver on a system that loses the first events. Each test takes the calls of the system from stand-ins.
@unittest.skipUnless(sys.platform == WINDOWS, "the module of the calls loads the libraries of Windows")
class LostEventTests(unittest.TestCase):
    # Starts with the pointer at START, another window in the foreground and nothing sent.
    def setUp(self) -> None:
        self.clock = FakeClock()
        self.lost: float = 0
        self.sent = 0
        self.position = START
        self.foreground = OTHER_WINDOW

    # Counts one event, and returns whether the system loses it.
    def loses_event(self) -> bool:
        self.sent += 1
        return self.sent <= self.lost

    # Stands in for the sending of a move to TARGET.
    def send_input(self, _: object) -> None:
        if not self.loses_event():
            self.position = TARGET

    # Stands in for the request to bring the window to the foreground.
    def request_foreground(self, handle: int) -> None:
        if not self.loses_event():
            self.foreground = handle

    # Moves the pointer to TARGET.
    def move_pointer(self) -> None:
        from windows import win32
        from windows.windows_input_device import WindowsInputDevice

        with (mock.patch.object(win32, "send_input", self.send_input),
            mock.patch.object(win32, "cursor_position", lambda: self.position)):
            WindowsInputDevice(self.clock).move_pointer(Point(*TARGET))

    # Starts the app, whose window APP_WINDOW shows at once.
    def start_app(self) -> None:
        from windows import win32
        from windows.windows_app_process import WindowsAppProcess

        app = WindowsAppProcess(mock.Mock(), mock.Mock(), mock.Mock(), self.clock)

        with (mock.patch.object(app, "_shown_window", return_value=APP_WINDOW),
            mock.patch.object(win32, "request_foreground", self.request_foreground),
            mock.patch.object(win32, "foreground_window", lambda: self.foreground)):
            app.start()

    # A move and a request that arrive go out once.
    def test_an_event_that_arrives_goes_out_once(self) -> None:
        for act in (self.move_pointer, self.start_app):
            with self.subTest(act=act.__name__):
                self.sent = 0
                act()
                self.assertEqual(1, self.sent)

    # Windows loses the first move. The device sends it again.
    def test_a_lost_move_of_the_pointer_is_repeated(self) -> None:
        self.lost = 1

        self.move_pointer()

        self.assertEqual((TARGET, 2), (self.position, self.sent))

    # A fault: Windows loses every move. The step fails at its limit with the place of the pointer.
    def test_a_pointer_that_never_moves_fails_the_step(self) -> None:
        from windows.windows_input_device import POINTER_LIMIT_SECONDS, POLL_SECONDS

        self.lost = inf

        with self.assertRaisesRegex(StepFailure, r"^move the pointer: expected the pointer at \(490, 56\) within 2 "
            r"seconds; last observed \(495, 61\)$"):
            self.move_pointer()

        self.assertGreater(self.sent, 1)
        self.assertLess(self.sent, POINTER_LIMIT_SECONDS / POLL_SECONDS / 10)
        self.assertLess(self.clock.now(), POINTER_LIMIT_SECONDS + 2 * POLL_SECONDS)

    # Windows ignores the first request for the foreground. The start asks again.
    def test_a_lost_request_for_the_foreground_is_repeated(self) -> None:
        self.lost = 1

        self.start_app()

        self.assertEqual((APP_WINDOW, 2), (self.foreground, self.sent))

    # A fault: Windows ignores every request. The start fails at its limit with the window in the foreground.
    def test_a_window_that_never_gets_the_foreground_fails_the_start(self) -> None:
        from windows.windows_app_process import FOREGROUND_LIMIT_SECONDS

        self.lost = inf

        with self.assertRaisesRegex(StepFailure, "^bring the window to the foreground: expected window 7 in the "
            "foreground within 5 seconds; last observed 8$"):
            self.start_app()

        self.assertGreater(self.sent, 1)
        self.assertLessEqual(self.sent, FOREGROUND_LIMIT_SECONDS + 1)
