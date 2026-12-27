# Contract tests of how the live tests give the app's window a place on macOS when the system loses the request. They
# run on every system, on stand-ins for the free area and for the window.
import re
import unittest
from math import inf
from types import SimpleNamespace
from unittest import mock

from desktop.limits import WAIT_SECONDS
from desktop.mac_system import MacSystem
from driver.rectangle import Rectangle
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.synchronizer import Synchronizer
from driver.window_state import WindowState
from fakes.controls import APP_TITLE, APP_WINDOW
from fakes.fake_app_process import FakeAppProcess
from fakes.fake_clock import FakeClock
from fakes.lost_mac_requests import LostMacRequests

FREE_AREA = Rectangle(0, 0, 1000, 800)
SIZE = (400, 300)

# The place of a window of SIZE in the middle of FREE_AREA.
MIDDLE = Rectangle(300, 250, 400, 300)


# The frame of macOS on a system that loses the first requests.
class MacFrameTests(unittest.TestCase):
    # Builds the frame of a running app whose window is at APP_WINDOW.
    def setUp(self) -> None:
        self.requests = LostMacRequests("the app gave no answer when asked to set AXSize")
        self.bounds = APP_WINDOW
        clock = FakeClock()
        app = FakeAppProcess([])
        app.start()
        self.session = SimpleNamespace(read_window=self.read_window, waits=Synchronizer(clock, app))
        target = SimpleNamespace(app=SimpleNamespace(place_window=self.place_window))
        self.frame = MacSystem(clock).frame(target)
        patch = mock.patch("desktop.mac_system.read_visible_area", return_value=FREE_AREA)
        self.addCleanup(patch.stop)
        patch.start()

    # The state of the window.
    def read_window(self) -> WindowState:
        return WindowState(APP_TITLE, self.bounds, True, True, ShowState.NORMAL)

    # Gives the window the bounds, unless the system loses the request, which then fails or has no effect.
    def place_window(self, bounds: Rectangle) -> None:
        if self.requests.arrives():
            self.bounds = bounds

    # A request that arrives goes out once.
    def test_a_request_that_arrives_goes_out_once(self) -> None:
        self.frame.make_room(self.session, SIZE)

        self.assertEqual((MIDDLE, 1), (self.bounds, self.requests.sent))

    # The app gives no answer to the first request, or the request has no effect. The frame asks again.
    def test_a_lost_request_is_repeated(self) -> None:
        self.requests.lost = 1

        for fails_when_lost in (True, False):
            with self.subTest(fails_when_lost=fails_when_lost):
                self.requests.fails_when_lost = fails_when_lost
                self.requests.sent = 0
                self.bounds = APP_WINDOW

                self.frame.make_room(self.session, SIZE)

                self.assertEqual((MIDDLE, 2), (self.bounds, self.requests.sent))

    # A fault: no request has an effect. The step fails at its limit with the state of the window.
    def test_a_window_that_keeps_its_place_fails_the_step(self) -> None:
        self.requests.lost = inf
        self.requests.fails_when_lost = False

        place = (MIDDLE.left, MIDDLE.top, MIDDLE.width, MIDDLE.height)

        with self.assertRaisesRegex(StepFailure, f"^place the window: expected the window at {re.escape(f'{place}')} "
            rf"within {WAIT_SECONDS} seconds; last observed WindowState\(.*left=40, top=40"):
            self.frame.make_room(self.session, SIZE)

        self.assertGreater(self.requests.sent, 1)
        self.assertLessEqual(self.requests.sent, WAIT_SECONDS + 1)
