# Contract tests of the input of the macOS driver: the turns of the wheel, what the driver does when the system fails
# the question which app is under the pointer or the sending of a key, and the clock of its exact waits. They run the
# driver's own code on every system, on stand-ins for the system calls.
import unittest
from contextlib import nullcontext
from types import SimpleNamespace
from unittest import mock

from driver.driver_error import DriverError
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.permission_refused import PermissionRefused
from driver.point import Point
from driver.step_failure import StepFailure
from driver.synchronizer import POLL_SECONDS
from fakes.fake_clock import FakeClock
from macos.app_only_input_device import ANSWER_SECONDS, AppOnlyInputDevice
from macos.core_graphics import BOUNDS, LAYER, OWNER_ID, OWNER_NAME
from macos.exact_clock import ExactClock
from macos.quartz_input_device import KEY_CODES, QuartzInputDevice

APP = 7
OTHER_APP = 8
ELEMENT = 1
NOT_FOUND = "failed to find the element with error -25208"

# The place of the flags among the arguments of a sent key.
FLAGS = 2


# The clicks, the wheel and the keys of the macOS driver.
class MacInputTests(unittest.TestCase):
    # Builds the device over the app, whose element is under the pointer.
    def setUp(self) -> None:
        self.clock = FakeClock()
        self.graphics = mock.Mock()
        self.graphics.pointer.return_value = Point(10, 20)
        self.graphics.windows_on_screen.return_value = []
        self.accessibility = mock.Mock()
        self.accessibility.element_at.side_effect = lambda point: nullcontext(ELEMENT)
        self.accessibility.attributes.side_effect = lambda element, names: nullcontext(None)
        self.accessibility.process_id.return_value = APP
        self.device = AppOnlyInputDevice(self.graphics, self.clock, self.accessibility, SimpleNamespace(process_id=APP))

    # The system fails the first question for the element under the pointer. The device asks again and clicks.
    def test_a_click_bears_one_failed_question(self) -> None:
        self.accessibility.element_at.side_effect = [DriverError(NOT_FOUND), nullcontext(ELEMENT)]

        self.device.click(MouseButton.LEFT, 1)

        self.assertEqual(2, self.graphics.post_mouse.call_count)

    # A fault: the system fails every question. The click fails with the call's own message after ANSWER_SECONDS.
    def test_a_click_without_any_answer_fails_within_its_limit(self) -> None:
        self.accessibility.element_at.side_effect = DriverError(NOT_FOUND)

        with self.assertRaisesRegex(DriverError, NOT_FOUND):
            self.device.click(MouseButton.LEFT, 1)

        self.assertGreaterEqual(self.clock.seconds, ANSWER_SECONDS)
        self.assertLess(self.clock.seconds, ANSWER_SECONDS + 2 * POLL_SECONDS)
        self.graphics.post_mouse.assert_not_called()

    # A fault: another app is under the pointer, or the system refuses the permission. The press fails at once.
    def test_a_press_over_another_app_or_without_permission_fails_at_once(self) -> None:
        self.accessibility.process_id.return_value = OTHER_APP

        with self.assertRaisesRegex(StepFailure, f"process {OTHER_APP}"):
            self.device.press_button(MouseButton.LEFT)

        self.accessibility.element_at.side_effect = PermissionRefused("Accessibility")

        with self.assertRaises(PermissionRefused):
            self.device.press_button(MouseButton.LEFT)

        self.assertEqual(2, self.accessibility.element_at.call_count)
        self.graphics.post_mouse.assert_not_called()

    # A window that covers the app is named before the app's own, and one beside the point is left out.
    def test_the_place_of_a_press_names_each_window_over_it(self) -> None:
        self.graphics.windows_on_screen.return_value = [{OWNER_NAME: name, OWNER_ID: process, LAYER: layer,
            BOUNDS: {"X": left, "Y": 0, "Width": 100, "Height": 100}}
            for name, process, layer, left in (("Dock", 5, 20, 200), ("Cover", OTHER_APP, 25, 0),
            ("Safari", APP, 0, 0))]

        self.assertEqual("the window of Cover (process 8, layer 25) over that of Safari (process 7, layer 0)",
            self.device.describe_place(Point(10, 20)))
        self.assertEqual("no window", self.device.describe_place(Point(150, 20)))

    # Each notch of the wheel turns it by one line, which a number below 0 turns toward the user. A fault: another app
    # is under the pointer. The step fails before the wheel turns.
    def test_the_wheel_turns_over_the_app_alone(self) -> None:
        self.device.turn_wheel(2)
        self.assertEqual([mock.call(-1, 0)] * 2, self.graphics.post_wheel.call_args_list)

        self.accessibility.process_id.return_value = OTHER_APP

        with self.assertRaisesRegex(StepFailure, f"turn the wheel.*process {OTHER_APP}"):
            self.device.turn_wheel(1)

        self.assertEqual(2, self.graphics.post_wheel.call_count)

    # A held modifier key sets its flag on the keys that follow. A fault: the system refuses the permission as the
    # modifier goes down. The keys that follow carry no flag of it.
    def test_only_a_modifier_that_was_sent_changes_the_keys_that_follow(self) -> None:
        for error, flags in ((None, KEY_CODES[Key.COMMAND].modifier), (PermissionRefused("Accessibility"), 0)):
            with self.subTest(error=error):
                device = QuartzInputDevice(self.graphics, self.clock)
                self.graphics.post_key.side_effect = error

                with nullcontext() if error is None else self.assertRaises(PermissionRefused):
                    device.press_key(Key.COMMAND)

                self.graphics.post_key.side_effect = None
                device.press_key("t")
                self.assertEqual(flags, self.graphics.post_key.call_args.args[FLAGS])

    # The exact clock looks at the time until the wait is over, and never hands the system a time to sleep.
    def test_the_exact_clock_stays_awake_until_the_wait_is_over(self) -> None:
        with mock.patch("driver.clock.time") as system_time:
            system_time.monotonic.side_effect = [5, 5.25, 5.5, 5.75, 6]
            ExactClock().sleep(1)

        self.assertEqual([mock.call(0)] * 3, system_time.sleep.call_args_list)
