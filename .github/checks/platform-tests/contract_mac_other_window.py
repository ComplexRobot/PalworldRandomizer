# Contract tests of how the macOS driver brings the other window of the cases to the foreground when macOS loses the
# request. They run the driver's own code on every system, on stand-ins for the program that shows the window and for
# the accessibility calls.
import unittest
from collections.abc import Iterator
from contextlib import contextmanager, nullcontext
from math import inf
from unittest import mock

from driver.driver_error import DriverError
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from fakes.fake_clock import FakeClock
from fakes.lost_mac_requests import LostMacRequests
from macos import mac_other_window
from macos.accessibility_attributes import FRONTMOST

AREA = Rectangle(0, 0, 10, 10)
APPLICATION = 1
SILENCE = "the app gave no answer when asked to set AXFrontmost"


# The other window on a macOS that loses the first requests.
class MacOtherWindowTests(unittest.TestCase):
    # Puts the stand-ins in place of the program, which shows its window at once, and of the calls.
    def setUp(self) -> None:
        self.clock = FakeClock()
        self.requests = LostMacRequests(SILENCE)
        self.is_in_front = False
        accessibility = mock.Mock()
        accessibility.application.side_effect = lambda process_id: nullcontext(APPLICATION)
        accessibility.attributes.side_effect = self.attributes
        accessibility.set_boolean.side_effect = self.set_boolean
        program = mock.Mock(pid=7)
        program.stdout.readline.return_value = f"{mac_other_window.READY}\n"

        for name, stand_in in (("Clock", self.clock), ("CoreFoundation", mock.Mock()),
            ("Accessibility", accessibility), ("subprocess.Popen", program)):
            patch = mock.patch(f"macos.mac_other_window.{name}", return_value=stand_in)
            self.addCleanup(patch.stop)
            patch.start()

    # Whether the app is in front.
    @contextmanager
    def attributes(self, element: int, names: tuple[str, ...]) -> Iterator[dict[str, object]]:
        self.assertEqual((APPLICATION, (FRONTMOST,)), (element, names))
        yield {FRONTMOST: self.is_in_front}

    # Brings the app to the front, unless macOS loses the request, which then fails or has no effect.
    def set_boolean(self, element: int, name: str, value: bool) -> None:
        self.assertEqual((APPLICATION, FRONTMOST, True), (element, name, value))

        if self.requests.arrives():
            self.is_in_front = True

    # A request that arrives goes out once.
    def test_a_request_that_arrives_goes_out_once(self) -> None:
        mac_other_window.MacOtherWindow().open_over(AREA)

        self.assertEqual((True, 1), (self.is_in_front, self.requests.sent))

    # The app of the window gives no answer to the first request, or the request has no effect. The window asks again.
    def test_a_lost_request_is_repeated(self) -> None:
        self.requests.lost = 1

        for fails_when_lost in (True, False):
            with self.subTest(fails_when_lost=fails_when_lost):
                self.requests.fails_when_lost = fails_when_lost
                self.requests.sent = 0
                self.is_in_front = False

                mac_other_window.MacOtherWindow().open_over(AREA)

                self.assertEqual((True, 2), (self.is_in_front, self.requests.sent))

    # A fault: the app of the window never answers a request. The step fails with that at the limit.
    def test_an_app_that_never_answers_fails_the_step(self) -> None:
        self.requests.lost = inf

        with self.assertRaisesRegex((StepFailure, DriverError), f"{SILENCE}$"):
            mac_other_window.MacOtherWindow().open_over(AREA)

        self.assertGreater(self.requests.sent, 1)
        self.assertLessEqual(self.requests.sent,
            mac_other_window.START_SECONDS / mac_other_window.FRONT_REPEAT_SECONDS + 1)
        self.assertGreaterEqual(self.clock.now(), mac_other_window.START_SECONDS)
        self.assertLess(self.clock.now(), mac_other_window.START_SECONDS + 1)
