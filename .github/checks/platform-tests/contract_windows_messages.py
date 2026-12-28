# Contract tests of the click on a message of the app that another window can cover. They run on Windows, on stand-ins
# for the calls of the system.
import sys
import unittest
from math import inf
from unittest import mock

from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role
from driver.step_failure import StepFailure
from driver.systems import WINDOWS
from fakes.fake_target import FakeTarget
from fakes.lost_requests import LostRequests

# The id of the app's process, and the handles of its message and of the window of another program.
APP_PROCESS = 5
MESSAGE = 7
TERMINAL = 8

BUTTON = Control(Role.BUTTON, "OK", Rectangle(700, 380, 60, 20))
MOVE = "move 730,390"
CLICK = [MOVE, "click left 1"]


# The message on a system that brings a window to the front when a program asks after its first input, unless the system
# loses the request.
@unittest.skipUnless(sys.platform == WINDOWS, "the module of the calls loads the libraries of Windows")
class WindowsMessagesTests(unittest.TestCase):
    # Starts with the terminal over the message.
    def setUp(self) -> None:
        from windows import win32
        from windows.windows_messages import DIALOG_CLASS, windows_messages

        classes = {MESSAGE: DIALOG_CLASS, TERMINAL: "Terminal"}
        self.front = TERMINAL
        self.requests = LostRequests()
        self.fake = FakeTarget()
        self.enterContext(mock.patch.multiple(win32, top_level_windows=lambda: [TERMINAL, MESSAGE],
            window_process_id=lambda handle: APP_PROCESS if handle == MESSAGE else 0, is_visible=lambda _: True,
            is_owned=lambda _: False, window_class=classes.get, window_title=lambda handle: f"Window {handle}",
            window_at=lambda _: self.front, request_foreground=self.request_foreground))
        self.enterContext(mock.patch("windows.windows_messages.WindowsInputDevice",
            return_value=self.fake.input_device))
        self.messages = windows_messages(APP_PROCESS, self.fake.clock)

    # Stands in for the request to bring the window to the front.
    def request_foreground(self, handle: int) -> None:
        if self.requests.arrives() and self.fake.inputs():
            self.front = handle

    # A message in front gets the click without a request.
    def test_a_message_in_front_gets_the_click(self) -> None:
        self.front = MESSAGE

        self.messages.click(BUTTON)

        self.assertEqual((CLICK, 0), (self.fake.inputs(), self.requests.sent))

    # A covered message comes to the front and gets one click, also when Windows loses the first request.
    def test_a_covered_message_comes_to_the_front_before_the_click(self) -> None:
        self.requests.lost = 1

        self.messages.click(BUTTON)

        self.assertEqual((MESSAGE, CLICK, 2), (self.front, self.fake.inputs(), self.requests.sent))

    # A fault: the other window stays over the message. The step fails with its name and does not click.
    def test_a_message_that_stays_covered_gets_no_click(self) -> None:
        from windows.windows_messages import FRONT_LIMIT_SECONDS

        self.requests.lost = inf

        with self.assertRaisesRegex(StepFailure, f"^click 'OK' in the message: expected window {MESSAGE} at the "
            f"button within {FRONT_LIMIT_SECONDS} seconds; last observed .*title='Window {TERMINAL}'"):
            self.messages.click(BUTTON)

        self.assertEqual([MOVE], self.fake.inputs())
