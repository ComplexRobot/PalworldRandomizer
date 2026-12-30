# Contract tests of Synchronizer, the waits of a case in real seconds.
import unittest
from collections.abc import Callable
from unittest import mock

from driver.clock import Clock
from driver.control_left_error import ControlLeftError
from driver.driver_error import DriverError
from driver.permission_refused import PermissionRefused
from driver.step_failure import StepFailure
from driver.synchronizer import ANSWER_SECONDS, POLL_SECONDS, Synchronizer
from driver.transient_error import TransientError
from fakes.fake_target import FakeTarget


# Synchronizer on fakes.
class SynchronizerTests(unittest.TestCase):
    # Builds the waits on a fresh fake target whose app runs.
    def setUp(self) -> None:
        self.fake = FakeTarget()
        self.fake.app.start()
        self.waits = Synchronizer(self.fake.clock, self.fake.app)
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
        tabs = self.waits.wait_until("add a tab", "3 tabs", self.reader(1, 2, 3, 4), lambda count: count == 3, 5)

        self.assertEqual(3, tabs)
        self.assertEqual(3, self.reads)

    # A fault: the state never comes. The wait fails once its limit passed and names the value it read last.
    def test_a_wait_fails_once_its_limit_passed_and_names_the_last_value(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            self.waits.wait_until("add a tab", "3 tabs", self.reader(1, 2), lambda count: count == 3, 5)

        self.assertEqual("add a tab: expected 3 tabs within 5 seconds; last observed 2", str(raised.exception))
        self.assertGreaterEqual(self.fake.clock.seconds, 5)
        self.assertLess(self.fake.clock.seconds, 5 + 2 * POLL_SECONDS)

    # A fault: each read takes 3 seconds, as a slow listing can. The limit counts seconds, not reads.
    def test_a_wait_counts_real_seconds_not_reads(self) -> None:
        # Takes 3 seconds.
        def slow_read() -> int:
            self.fake.clock.sleep(3)
            return 1

        with self.assertRaises(StepFailure):
            self.waits.wait_until("add a tab", "2 tabs", slow_read, lambda count: count == 2, 10)

        self.assertGreaterEqual(self.fake.clock.seconds, 10)
        self.assertLess(self.fake.clock.seconds, 10 + 3 + 2 * POLL_SECONDS)

    # A fault: the app exits during the wait. The wait fails at its next read, long before its limit.
    def test_a_wait_fails_at_once_when_the_app_exits(self) -> None:
        # Ends the app during the read.
        def read_then_exit() -> int:
            self.fake.app.running = False
            return 1

        with self.assertRaises(StepFailure) as raised:
            self.waits.wait_until("add a tab", "2 tabs", read_then_exit, lambda count: count == 2, 60)

        self.assertEqual("add a tab: expected the app still running; last observed the app exited",
            str(raised.exception))
        self.assertLess(self.fake.clock.seconds, 1)

    # A fault: the app reports an uncaught error during the wait. The wait fails at once and quotes it.
    def test_a_wait_fails_at_once_on_an_uncaught_error(self) -> None:
        # Lets the app report an error during the read.
        def read_then_throw() -> int:
            self.fake.app.errors.append("TypeError: tab is undefined")
            return 1

        with self.assertRaises(StepFailure) as raised:
            self.waits.wait_until("add a tab", "2 tabs", read_then_throw, lambda count: count == 2, 60)

        self.assertEqual("add a tab: expected no uncaught error; last observed 1 uncaught errors: TypeError: tab is "
            "undefined", str(raised.exception))
        self.assertLess(self.fake.clock.seconds, 1)

    # A read that fails its own step, such as an empty control tree before the page loaded, is a state not there yet.
    def test_a_read_that_fails_its_step_counts_as_a_state_not_there_yet(self) -> None:
        # Fails twice, and then returns a value.
        def read() -> int:
            self.reads += 1

            if self.reads < 3:
                raise StepFailure("read the controls", "at least one control", "no control")

            return 2

        self.assertEqual(2, self.waits.wait_until("load", "2 tabs", read, lambda count: count == 2, 5))

    # A fault: the read fails its step until the limit. The wait names what that read observed.
    def test_a_wait_on_a_read_that_keeps_failing_names_what_it_observed(self) -> None:
        # Fails each time.
        def read() -> int:
            raise StepFailure("read the controls", "at least one control", "no control")

        with self.assertRaises(StepFailure) as raised:
            self.waits.wait_until("load", "2 tabs", read, lambda count: count == 2, 5)

        self.assertEqual("load: expected 2 tabs within 5 seconds; last observed no control", str(raised.exception))

    # A read without an answer and one that a control left count as reads of a state not there yet.
    def test_a_wait_goes_on_after_an_unanswered_read_and_a_control_that_left(self) -> None:
        read = mock.Mock(side_effect=[TransientError("no answer"), ControlLeftError("a control left"), 2])

        self.assertEqual(2, self.waits.wait_until("load", "2 tabs", read, lambda count: count == 2, 5))

    # A fault: no read gets an answer. The wait fails at its limit and names the call without an answer.
    def test_a_wait_without_any_answer_names_the_unanswered_call(self) -> None:
        read = mock.Mock(side_effect=TransientError("no answer to the read of the tabs"))

        with self.assertRaises(StepFailure) as raised:
            self.waits.wait_until("load", "2 tabs", read, lambda count: count == 2, 5)

        self.assertEqual("load: expected 2 tabs within 5 seconds; last observed no answer to the read of the tabs",
            str(raised.exception))
        self.assertGreaterEqual(self.fake.clock.seconds, 5)

    # A fault: a read fails for a reason that stays. The wait ends at once with the failure's own message.
    def test_another_failure_of_the_driver_ends_a_wait_at_once(self) -> None:
        with self.assertRaisesRegex(DriverError, "^the app shows 2 windows$"):
            self.waits.wait_until("load", "2 tabs", mock.Mock(side_effect=DriverError("the app shows 2 windows")),
                lambda count: count == 2, 60)

        self.assertEqual(0, self.fake.clock.seconds)

    # A fault: the system refuses a permission during a wait. The wait ends at once with the refusal.
    def test_a_permission_refusal_ends_a_wait_at_once(self) -> None:
        # Is refused the permission.
        def read() -> int:
            raise PermissionRefused("Accessibility")

        with self.assertRaises(PermissionRefused) as raised:
            self.waits.wait_until("load", "2 tabs", read, lambda count: count == 2, 60)

        self.assertEqual("the system refused the permission Accessibility", str(raised.exception))
        self.assertEqual(0, self.fake.clock.seconds)

    # The page starts to scroll after a second and then moves every tenth of one. The wait returns the place at the end,
    # and neither the one before the scroll nor one on the way, at which two reads in a row can find the page.
    def test_a_wait_for_rest_returns_the_place_after_a_scroll(self) -> None:
        # How far down a control on the page is.
        def top() -> int:
            return 100 - 10 * min(max(int((self.fake.clock.seconds - 1) * 10), 0), 6)

        place = self.waits.wait_at_rest("turn the wheel", "the page further down", top, lambda now: now < 100, 0.25, 5)

        self.assertEqual(40, place)

    # A fault: the page never stops. The wait fails once its limit passed and names the last two places.
    def test_a_wait_for_rest_fails_while_the_page_moves(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            self.waits.wait_at_rest("turn the wheel", "the page at rest", lambda: int(self.fake.clock.seconds * 10),
                lambda _: True, 0.25, 5)

        self.assertRegex(str(raised.exception),
            r"^turn the wheel: expected the page at rest within 5 seconds; last observed \(\d+, \d+\)$")
        self.assertGreaterEqual(self.fake.clock.seconds, 5)

    # A hold passes when the state stays for its seconds, and reads until they passed.
    def test_a_hold_passes_when_the_state_stays_for_its_seconds(self) -> None:
        place = self.waits.hold("release over another window", "the tab at 100", self.reader(100),
            lambda left: left == 100, 2)

        self.assertEqual(100, place)
        self.assertGreaterEqual(self.fake.clock.seconds, 2)
        self.assertGreater(self.reads, 1)

    # A fault: the tab still follows the pointer after the release. The hold fails at the first move.
    def test_a_hold_fails_when_the_state_changes_within_its_seconds(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            self.waits.hold("release over another window", "the tab at 100", self.reader(100, 100, 140),
                lambda left: left == 100, 2)

        self.assertEqual("release over another window: expected the tab at 100 for 2 seconds; last observed 140",
            str(raised.exception))
        self.assertEqual(3, self.reads)

    # A hold of no seconds still reads once.
    def test_a_hold_of_no_seconds_reads_once(self) -> None:
        self.waits.hold("start", "a tab", self.reader(1), lambda count: count == 1, 0)

        self.assertEqual(1, self.reads)

    # A fault: a read fails its step during a hold. The hold fails at once, since a state that must stay is gone, and
    # names both steps.
    def test_a_read_that_fails_its_step_fails_a_hold(self) -> None:
        # Fails each time.
        def read() -> int:
            raise StepFailure("read the controls", "at least one control", "no control")

        with self.assertRaises(StepFailure) as raised:
            self.waits.hold("start", "a tab", read, lambda count: count == 1, 5)

        self.assertEqual("start: expected a tab for 5 seconds; last observed read the controls: expected at least one "
            "control; last observed no control", str(raised.exception))
        self.assertEqual(0, self.fake.clock.seconds)

    # The app gives no answer for a second at the end of a hold. The hold ends once a read gets one again.
    def test_a_hold_goes_on_after_an_unanswered_read(self) -> None:
        # Gives no answer in the third second.
        def read() -> int:
            if 2 <= self.fake.clock.seconds < 3:
                raise TransientError("no answer")

            return 1

        self.waits.hold("start", "a tab", read, lambda count: count == 1, 2)
        self.assertGreaterEqual(self.fake.clock.seconds, 3)

    # A fault: no read of a hold gets an answer. The hold fails ANSWER_SECONDS after its end and names the call.
    def test_a_hold_without_any_answer_names_the_unanswered_call(self) -> None:
        read = mock.Mock(side_effect=TransientError("no answer to the read of the tabs"))

        with self.assertRaises(StepFailure) as raised:
            self.waits.hold("start", "a tab", read, lambda count: count == 1, 2)

        self.assertEqual("start: expected a tab for 2 seconds; last observed no answer to the read of the tabs",
            str(raised.exception))
        self.assertGreaterEqual(self.fake.clock.seconds, 2 + ANSWER_SECONDS)
        self.assertLess(self.fake.clock.seconds, 2 + ANSWER_SECONDS + 2 * POLL_SECONDS)

    # A fault: the app exits within the seconds of a hold, as an app that dies after its window opened does.
    def test_a_hold_fails_when_the_app_exits_within_its_seconds(self) -> None:
        # Ends the app at the fifth read.
        def read() -> int:
            self.reads += 1

            if self.reads == 5:
                self.fake.app.running = False

            return 1

        with self.assertRaises(StepFailure) as raised:
            self.waits.hold("start", "the window open", read, lambda count: count == 1, 5)

        self.assertIn("expected the app still running", str(raised.exception))

    # A wait for the exit returns once the app exited, after the real seconds it took.
    def test_a_wait_for_the_exit_returns_once_the_app_exited(self) -> None:
        with mock.patch.object(self.fake.app, "is_running", side_effect=[True, True, False]):
            self.waits.wait_for_exit("click Close", 5)

        self.assertEqual(2 * POLL_SECONDS, self.fake.clock.now())

    # A fault: the app keeps running. The wait for the exit fails once its limit passed.
    def test_a_wait_for_the_exit_fails_while_the_app_keeps_running(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            self.waits.wait_for_exit("click Close", 5)

        self.assertEqual("click Close: expected the app exited within 5 seconds; last observed the app still running",
            str(raised.exception))

    # A fault: the app reports an uncaught error while it shuts down. The wait for the exit fails at once.
    def test_a_wait_for_the_exit_fails_at_once_on_an_uncaught_error(self) -> None:
        self.fake.app.errors.append("crash")

        with self.assertRaises(StepFailure) as raised:
            self.waits.wait_for_exit("click Close", 5)

        self.assertIn("expected no uncaught error; last observed 1 uncaught errors: crash", str(raised.exception))
        self.assertEqual(0, self.fake.clock.now())

    # The real clock moves on while it sleeps.
    def test_the_real_clock_moves_on_while_it_sleeps(self) -> None:
        clock = Clock()
        start = clock.now()
        clock.sleep(POLL_SECONDS)

        self.assertGreater(clock.now(), start)
