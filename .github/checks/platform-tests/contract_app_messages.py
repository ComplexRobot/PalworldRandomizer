# Contract tests of AppMessages: what it says while the app shows no message and when a message cannot be read.
import unittest

from driver.app_messages import AppMessages
from driver.driver_error import DriverError
from driver.no_window_error import NoWindowError
from driver.permission_refused import PermissionRefused
from driver.step_failure import StepFailure
from fakes.fake_target import FakeTarget

FAILURE = "the app shows 2 messages"


# The messages on fakes, with the controls of the fake app window as those of the message.
class AppMessagesTests(unittest.TestCase):
    # Builds the messages on a fresh fake target.
    def setUp(self) -> None:
        self.fake = FakeTarget()
        self.reader = self.fake.control_reader
        self.messages = AppMessages(self.reader, self.fake.input_device, self.fake.clock)

    # An app without a message has no controls of one.
    def test_an_app_without_a_message_has_no_controls_of_one(self) -> None:
        self.reader.error = NoWindowError("the app shows no message")

        self.assertEqual([], self.messages.controls())
        self.assertEqual({}, self.messages.buttons())

    # A fault: the message cannot be read. A look at it fails, and a wait for it names why in place of no controls.
    def test_a_message_that_cannot_be_read_says_why(self) -> None:
        self.reader.error = DriverError(FAILURE)

        with self.assertRaisesRegex(DriverError, FAILURE):
            self.messages.controls()

        with self.assertRaisesRegex(StepFailure, f"last observed {FAILURE}$"):
            self.messages.wait_for_message(5)

        self.assertGreaterEqual(self.fake.clock.seconds, 5)

    # A fault: the system refuses the permission. The wait ends at once.
    def test_a_refused_permission_ends_the_wait_at_once(self) -> None:
        self.reader.error = PermissionRefused("Accessibility")

        with self.assertRaises(PermissionRefused):
            self.messages.wait_for_message(5)

        self.assertEqual(0, self.fake.clock.seconds)
