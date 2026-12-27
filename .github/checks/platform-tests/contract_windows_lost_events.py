# Contract tests of how the Windows driver repeats a move of the pointer and a request for the foreground that Windows
# loses. They run on Windows, on stand-ins for the calls of the system.
import re
import sys
import unittest
from math import inf
from unittest import mock

from driver.point import Point
from driver.step_failure import StepFailure
from driver.systems import WINDOWS
from fakes.fake_clock import FakeClock
from fakes.lost_requests import LostRequests

# Where the pointer is before a move, and the point to which it goes.
START = (495, 61)
TARGET = (490, 56)

# The handle of the app's window, and that of the window that has the foreground before it.
APP_WINDOW = 7
OTHER_WINDOW = 8


# The Windows driver on a system that loses the first events. Each test takes the calls of the system from stand-ins.
@unittest.skipUnless(sys.platform == WINDOWS, "the module of the calls loads the libraries of Windows")
class LostEventTests(unittest.TestCase):
    # Starts with the pointer at START, another window in the foreground and nothing sent.
    def setUp(self) -> None:
        self.clock = FakeClock()
        self.requests = LostRequests()
        self.position = START
        self.foreground = OTHER_WINDOW

    # Stands in for the sending of a move to TARGET.
    def send_input(self, _: object) -> None:
        if self.requests.arrives():
            self.position = TARGET

    # Stands in for the request to bring the window to the foreground.
    def request_foreground(self, handle: int) -> None:
        if self.requests.arrives():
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
                self.requests.sent = 0
                act()
                self.assertEqual(1, self.requests.sent)

    # Windows loses the first move. The device sends it again.
    def test_a_lost_move_of_the_pointer_is_repeated(self) -> None:
        self.requests.lost = 1

        self.move_pointer()

        self.assertEqual((TARGET, 2), (self.position, self.requests.sent))

    # A fault: Windows loses every move. The step fails at its limit with the place of the pointer.
    def test_a_pointer_that_never_moves_fails_the_step(self) -> None:
        from windows.windows_input_device import POINTER_LIMIT_SECONDS, POINTER_REPEAT_SECONDS, POLL_SECONDS

        self.requests.lost = inf

        with self.assertRaisesRegex(StepFailure, f"^move the pointer: expected the pointer at {re.escape(f'{TARGET}')} "
            f"within {POINTER_LIMIT_SECONDS} seconds; last observed {re.escape(f'{START}')}$"):
            self.move_pointer()

        self.assertGreater(self.requests.sent, 1)
        self.assertLessEqual(self.requests.sent, POINTER_LIMIT_SECONDS / POINTER_REPEAT_SECONDS + 1)
        self.assertLess(self.clock.now(), POINTER_LIMIT_SECONDS + 2 * POLL_SECONDS)

    # Windows ignores the first request for the foreground. The start asks again.
    def test_a_lost_request_for_the_foreground_is_repeated(self) -> None:
        self.requests.lost = 1

        self.start_app()

        self.assertEqual((APP_WINDOW, 2), (self.foreground, self.requests.sent))

    # A fault: Windows ignores every request. The start fails at its limit with the window in the foreground.
    def test_a_window_that_never_gets_the_foreground_fails_the_start(self) -> None:
        from windows.windows_app_process import FOREGROUND_LIMIT_SECONDS

        self.requests.lost = inf

        with self.assertRaisesRegex(StepFailure, f"^bring the window to the foreground: expected window {APP_WINDOW} "
            f"in the foreground within {FOREGROUND_LIMIT_SECONDS} seconds; last observed {OTHER_WINDOW}$"):
            self.start_app()

        self.assertGreater(self.requests.sent, 1)
        self.assertLessEqual(self.requests.sent, FOREGROUND_LIMIT_SECONDS + 1)
