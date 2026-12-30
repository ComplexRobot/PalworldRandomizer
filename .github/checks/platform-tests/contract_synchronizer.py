# Contract tests of wait_until, which waits in real seconds, and of its clock.
import unittest
from collections.abc import Callable
from unittest import mock

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.step_failure import StepFailure
from driver.synchronizer import POLL_SECONDS, wait_until
from driver.transient_error import TransientError
from fakes.fake_clock import FakeClock


# The waits on a fake clock.
class WaitTests(unittest.TestCase):
    # Starts the clock and the count of the reads at 0.
    def setUp(self) -> None:
        self.clock = FakeClock()
        self.reads = 0

    # Returns the next of the values on each call, the last one again once they ran out, and counts the calls.
    def reader(self, *values: int) -> Callable[[], int]:
        # Counts the call and returns its value.
        def read() -> int:
            self.reads += 1
            return values[min(self.reads, len(values)) - 1]

        return read

    # A wait returns the first value it accepts, as soon as it reads it.
    def test_a_wait_returns_the_first_value_it_accepts(self) -> None:
        tabs = wait_until(self.clock, "add a tab", "3 tabs", self.reader(1, 2, 3, 4), lambda count: count == 3, 5)

        self.assertEqual(3, tabs)
        self.assertEqual(3, self.reads)

    # A fault: the state never comes. The wait fails once its limit passed and names the value it read last.
    def test_a_wait_fails_once_its_limit_passed_and_names_the_last_value(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            wait_until(self.clock, "add a tab", "3 tabs", self.reader(1, 2), lambda count: count == 3, 5)

        self.assertEqual("add a tab: expected 3 tabs within 5 seconds; last observed 2", str(raised.exception))
        self.assertGreaterEqual(self.clock.seconds, 5)
        self.assertLess(self.clock.seconds, 5 + 2 * POLL_SECONDS)

    # A fault: each read takes 3 seconds, as a slow listing can. The limit counts seconds, not reads.
    def test_a_wait_counts_real_seconds_not_reads(self) -> None:
        # Takes 3 seconds.
        def slow_read() -> int:
            self.clock.sleep(3)
            return 1

        with self.assertRaises(StepFailure):
            wait_until(self.clock, "add a tab", "2 tabs", slow_read, lambda count: count == 2, 10)

        self.assertGreaterEqual(self.clock.seconds, 10)
        self.assertLess(self.clock.seconds, 10 + 3 + 2 * POLL_SECONDS)

    # A read that fails its own step, such as an empty control tree before the page loaded, is a state not there yet.
    def test_a_read_that_fails_its_step_counts_as_a_state_not_there_yet(self) -> None:
        # Fails twice, and then returns a value.
        def read() -> int:
            self.reads += 1

            if self.reads < 3:
                raise StepFailure("read the controls", "at least one control", "no control")

            return 2

        self.assertEqual(2, wait_until(self.clock, "load", "2 tabs", read, lambda count: count == 2, 5))

    # A fault: the read fails its step until the limit. The wait names what that read observed.
    def test_a_wait_on_a_read_that_keeps_failing_names_what_it_observed(self) -> None:
        # Fails each time.
        def read() -> int:
            raise StepFailure("read the controls", "at least one control", "no control")

        with self.assertRaises(StepFailure) as raised:
            wait_until(self.clock, "load", "2 tabs", read, lambda count: count == 2, 5)

        self.assertEqual("load: expected 2 tabs within 5 seconds; last observed no control", str(raised.exception))

    # A fault: no read gets an answer. The wait fails at its limit and names the call without an answer.
    def test_a_wait_without_any_answer_names_the_unanswered_call(self) -> None:
        read = mock.Mock(side_effect=TransientError("no answer to the read of the tabs"))

        with self.assertRaises(StepFailure) as raised:
            wait_until(self.clock, "load", "2 tabs", read, lambda count: count == 2, 5)

        self.assertEqual("load: expected 2 tabs within 5 seconds; last observed no answer to the read of the tabs",
            str(raised.exception))
        self.assertGreaterEqual(self.clock.seconds, 5)

    # A fault: a read fails for a reason that stays. The wait ends at once with the failure's own message.
    def test_another_failure_of_the_driver_ends_a_wait_at_once(self) -> None:
        with self.assertRaisesRegex(DriverError, "^the app shows 2 windows$"):
            wait_until(self.clock, "load", "2 tabs", mock.Mock(side_effect=DriverError("the app shows 2 windows")),
                lambda count: count == 2, 60)

        self.assertEqual(0, self.clock.seconds)

    # The real clock moves on while it sleeps.
    def test_the_real_clock_moves_on_while_it_sleeps(self) -> None:
        clock = Clock()
        start = clock.now()
        clock.sleep(POLL_SECONDS)

        self.assertGreater(clock.now(), start)
