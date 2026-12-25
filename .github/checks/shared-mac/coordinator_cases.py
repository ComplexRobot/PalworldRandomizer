# The cases of the list that all Macs share: its order, the end of a Mac or of the coordinator, what a failed head does
# to those above it, the requests for a Mac and what the pull requests show. They run on a stand-in for GitHub.
import contextlib
import io
import subprocess
import time
import unittest
from collections.abc import Callable
from unittest import mock

import coordinator
from artifacts import PUBLICATION
from coordinator import ASK_SECONDS, ENDED_SECONDS, LOST_SECONDS
from fake_hub import QUEUED, FakeHub, waiting, work
from mac_run import COMPLETED, IN_PROGRESS
from mark import Mark
from pull_request import PullRequest
from result import SCRIPT_ENDED
from status import Status
from tests_state import TestsState

OUTAGE = subprocess.CalledProcessError(1, "gh", "", "HTTP 502")

# The state and the text that a pull request shows at the end of its way through the Macs.
GREEN = ("success", "Passed")


# The order in which the Macs get the heads.
class OrderCases(unittest.TestCase):
    # Heads with green tests go first, then those whose tests still run. The others are not tested.
    def test_green_goes_before_running_and_no_other_is_tested(self) -> None:
        hub = FakeHub(waiting(1, TestsState.RUNNING), waiting(2, TestsState.RED), waiting(3),
            waiting(4, TestsState.CANCELED), waiting(5, TestsState.MISSING), waiting(6))
        self.assertEqual([3, 6, 1], work(hub, 1))
        self.assertEqual({1: GREEN, 2: ("error", "Not tested: another test failed")},
            {number: hub.text(number) for number in (1, 2)})

    # A head goes after those that it contains.
    def test_those_that_others_contain_go_first(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3), waiting(4), contains={1: {2, 3}, 2: {3}})
        self.assertEqual([3, 2, 1, 4], work(hub, 1))

    # Heads whose Tests run has no publication yet go after the others.
    def test_a_head_that_makes_the_mac_wait_goes_last(self) -> None:
        running = [waiting(number, TestsState.RUNNING) for number in (1, 2, 4, 5)]
        hub = FakeHub(*running, waiting(3), contains={5: {1, 2, 4}, 2: {4}})
        hub.published = {2, 4}
        self.assertEqual([3, 4, 2, 1, 5], work(hub, 1))

    # No head has a publication. The Mac gets the first one, and the log says what it may wait for and how long it had
    # the head.
    def test_a_mac_starts_at_once_when_each_head_makes_it_wait_and_the_log_says_so(self) -> None:
        hub = FakeHub(waiting(1, TestsState.RUNNING), waiting(2, TestsState.RUNNING))

        with contextlib.redirect_stdout(io.StringIO()) as log:
            self.assertEqual([1, 2], work(hub, 7))

        self.assertIn(f"The Mac of run 7 gets #1 and may wait for the {PUBLICATION} of Tests run 1", log.getvalue())
        self.assertIn("The Mac of run 7 had #1 for 0 minutes", log.getvalue())

    # GitHub fails at the question about the first head, and the Mac gets the second.
    def test_an_error_with_the_publication_of_one_head_does_not_stop_the_others(self) -> None:
        hub = FakeHub(waiting(1, TestsState.RUNNING), waiting(2, TestsState.RUNNING))

        with mock.patch.object(hub, "artifact", side_effect=[OUTAGE, 1]):
            hub.start(1)

        self.assertEqual(2, hub.tested_by(1))

    # Two Macs get different heads. After each result comes the next head, also one that is new.
    def test_macs_share_the_list_and_take_what_comes_later(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3))
        macs = hub.start(1, 2)
        self.assertEqual((1, 2), (hub.tested_by(1), hub.tested_by(2)))
        hub.heads["head4"] = waiting(4)
        hub.finish(macs, 2)
        self.assertEqual((1, 3), (hub.tested_by(1), hub.tested_by(2)))
        hub.finish(macs, 1)
        self.assertEqual((4, 3, GREEN), (hub.tested_by(1), hub.tested_by(2), hub.text(1)))

    # A Mac that hands over its last result gets no head. The one that is left goes to the next Mac.
    def test_a_mac_without_time_gets_no_further_head(self) -> None:
        hub = FakeHub(waiting(1), waiting(2))
        macs = hub.start(1)
        hub.finish(macs, 1, is_last=True)
        self.assertEqual((None, GREEN), (hub.tested_by(1), hub.text(1)))
        hub.end(1)
        macs.look()
        hub.add_macs(1)
        macs.look()
        self.assertEqual(2, hub.tested_by(1))

    # A request that was canceled before it got a Mac is still in progress. It gets no head, until one with a Mac has
    # the same ID.
    def test_a_run_without_a_machine_gets_no_head(self) -> None:
        hub = FakeHub(waiting(1))
        run = hub.request(1, IN_PROGRESS)
        macs = hub.coordinator()
        macs.look()
        self.assertEqual((None, ("pending", "Waits for a Mac")), (hub.tested_by(run), hub.text(1)))
        hub.add_macs(run)
        macs.look()
        self.assertEqual(1, hub.tested_by(run))


# The end of one side while the other goes on, and faults of GitHub or the Mac.
class DeathCases(unittest.TestCase):
    # A second coordinator shows nothing anew, and takes the result that the first one waited for.
    def test_the_next_coordinator_goes_on_from_the_statuses(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3))
        hub.start(1, 2)
        before = len(hub.shown)
        hub.coordinator().look()
        self.assertEqual(before, len(hub.shown))
        hub.finish(hub.coordinator(), 1)
        self.assertEqual((3, 2, GREEN), (hub.tested_by(1), hub.tested_by(2), hub.text(1)))

    # The Mac of the first head ends without a result. The head waits, and another Mac tests it after the second one.
    def test_the_head_of_a_mac_that_dies_goes_to_another(self) -> None:
        hub = FakeHub(waiting(1), waiting(2))
        hub.start(1)
        hub.end(1)
        hub.coordinator().look()
        self.assertEqual(("pending",
            "Waits for a Mac. The last one gave no result. Macs that ended during its test: 1"), hub.text(1))
        self.assertEqual([2, 1], work(hub, 2))
        self.assertEqual(GREEN, hub.text(1))

    # A fault loses the result. The same Mac gets the other head, and another Mac tests the lost one.
    def test_a_fault_is_no_result_and_leaves_the_head_to_another_mac(self) -> None:
        hub = FakeHub(waiting(1), waiting(2))
        macs = hub.start(1)
        hub.finish(macs, 1, Mark.LOST)
        self.assertEqual((2, "pending"), (hub.tested_by(1), hub.text(1)[0]))
        hub.finish(macs, 1)
        self.assertIsNone(hub.tested_by(1))
        self.assertEqual([1], work(hub, 2))

    # A Mac loses the only head. While that Mac works, the head stays closed to it for LOST_SECONDS. Once its run has
    # ended, a new Mac is asked for after ENDED_SECONDS, and the repeated run may get the head again.
    def test_a_lost_head_waits_long_for_the_mac_that_works_and_shortly_after_its_end(self) -> None:
        for has_ended, seconds in ((False, LOST_SECONDS), (True, ENDED_SECONDS)):
            with self.subTest(has_ended=has_ended):
                hub = FakeHub(waiting(1))
                run = hub.request(1, age=ASK_SECONDS + 1)
                hub.finish(hub.start(run), run, Mark.LOST)

                if has_ended:
                    hub.end(run)

                hub.age_status(1, seconds - 60)
                hub.coordinator().look()
                self.assertEqual((None, []), (hub.tested_by(run), hub.asked))
                hub.age_status(1, seconds + 1)
                hub.coordinator().look()
                self.assertEqual((None, ["head1"]) if has_ended else (1, []), (hub.tested_by(run), hub.asked))

                if has_ended:
                    self.assertEqual([1], work(hub, run))
                    self.assertEqual(GREEN, hub.text(1))

    # Three Macs in a row end during the test of a head, or their script does. The head gets no further Mac until
    # somebody asks for one.
    def test_a_head_that_ends_three_macs_gets_no_further_one_until_somebody_asks(self) -> None:
        for lose in (FakeHub.end, lambda hub, run: hub.hand_over(run, Mark.LOST, text=SCRIPT_ENDED)):
            hub = FakeHub(waiting(1))

            for count in (1, 2, 3):
                self.lose(hub, count, lose)

                if count < 3:
                    self.assertEqual(("pending", f"Waits for a Mac. Macs that ended during its test: {count}"),
                        hub.text(1))

            self.assertEqual(("error", "Not tested: 3 Macs in a row ended during its test. Start Mac tests by hand for "
                "another try"), hub.text(1))
            self.assertEqual(([], ["head1"] * 2), (work(hub, 4), hub.asked))
            hub.request(1, is_asked_for=True)
            self.assertEqual([1], work(hub, 5))

    # Five Macs in a row lose the head by a fault, and it still waits for a Mac.
    def test_faults_of_github_never_bar_a_head(self) -> None:
        hub = FakeHub(waiting(1))

        for run in range(1, 6):
            self.lose(hub, run, lambda hub, run: hub.hand_over(run, Mark.LOST))
            self.assertEqual(("pending", "Waits for a Mac"), hub.text(1))

    # Gives the head to the Mac of the run, which loses it in the way of the function and ends, and lets the wait pass.
    # Each look belongs to a coordinator of its own.
    def lose(self, hub: FakeHub, run: int, lose: Callable[[FakeHub, int], None]) -> None:
        hub.start(run)
        self.assertEqual(1, hub.tested_by(run))
        lose(hub, run)
        hub.coordinator().look()
        hub.end(run)
        hub.age_status(1, ENDED_SECONDS + 1)
        hub.coordinator().look()

    # GitHub fails at the result of the first head, which stays with its Mac. The second gets its result, and the third
    # a Mac.
    def test_an_error_with_one_head_keeps_its_status_and_does_not_stop_the_others(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3))
        macs = hub.start(1, 2)
        result = hub.result

        # Fails for the first pull request and gives the result of the others.
        def fail_for_first(pull_request: PullRequest) -> tuple[Status, bool] | None:
            if pull_request.number == 1:
                raise OUTAGE

            return result(pull_request)

        with mock.patch.object(hub, "result", side_effect=fail_for_first):
            hub.finish(macs, 2)

        self.assertEqual((1, 3, GREEN), (hub.tested_by(1), hub.tested_by(2), hub.text(2)))

    # The last Mac has ended, and the look at its result fails. The coordinator stays, and the next look takes it.
    def test_the_coordinator_stays_for_a_head_in_test_whose_mac_ended(self) -> None:
        hub = FakeHub(waiting(1))
        macs = hub.start(1)
        hub.hand_over(1)
        hub.end(1)

        with mock.patch.object(hub, "result", side_effect=OUTAGE):
            self.assertTrue(macs.look())

        self.assertEqual("pending", hub.text(1)[0])
        macs.look()
        self.assertEqual(GREEN, hub.text(1))
        self.assertFalse(macs.look())

    # GitHub does not take the new status of the first of two heads. The second one gets its own, and the coordinator
    # stays until the first one has it, too.
    def test_the_coordinator_stays_until_github_took_each_status(self) -> None:
        hub = FakeHub(waiting(1, TestsState.RED), waiting(2, TestsState.RED))
        macs = hub.coordinator()
        show = hub.show

        # Refuses the status of the first head and takes that of the other.
        def refuse_first(head: str, status: Status) -> None:
            if head == "head1":
                raise OUTAGE

            show(head, status)

        with mock.patch.object(hub, "show", side_effect=refuse_first):
            self.assertTrue(macs.look())

        self.assertEqual("", hub.text(1)[0])
        self.assertEqual("error", hub.text(2)[0])
        self.assertFalse(macs.look())
        self.assertEqual("error", hub.text(1)[0])

    # Two looks fail, and the coordinator looks on until nothing is left to do.
    def test_an_outage_is_waited_out(self) -> None:
        macs = FakeHub().coordinator()

        with mock.patch.object(coordinator, "LOOK_SECONDS", 0), \
            mock.patch.object(macs, "look", side_effect=[True, OUTAGE, OUTAGE, True, False]) as look:
            self.assertFalse(macs.work(time.time() + 60))

        self.assertEqual(5, look.call_count)

    # A coordinator whose time is over before its first look returns that something may be left.
    def test_a_coordinator_without_time_for_a_look_leaves_the_work_to_the_next(self) -> None:
        self.assertTrue(FakeHub().coordinator().work(0))


# What the end of a test means for its head and for those that contain it.
class FailureCases(unittest.TestCase):
    # The first head fails, so those that contain it name it and wait. When it passes, they are tested.
    def test_those_above_a_failed_head_name_it_until_it_turns_green(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3), waiting(4), contains={2: {1}, 3: {2, 1}})
        self.assertEqual([1, 4], work(hub, 1, failing=(1,)))
        contains = ("error", "Contains the head of #1, which failed on macOS")
        self.assertEqual([("failure", "failed"), contains, contains, GREEN],
            [hub.text(number) for number in range(1, 5)])
        hub.request(1, is_asked_for=True)
        self.assertEqual([1, 2, 3], work(hub, 2))
        self.assertEqual([GREEN] * 4, [hub.text(number) for number in range(1, 5)])

    # The second head passes during the test of the first, which it contains. It turns green only after that one has
    # passed.
    def test_a_passed_head_waits_for_the_one_below_and_keeps_its_result(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), contains={2: {1}})
        macs = hub.start(1, 2)
        hub.finish(macs, 2)
        self.assertEqual(("pending", "Passed. Waits for #1, whose head it contains"), hub.text(2))
        hub.finish(macs, 1, Mark.FAILED)
        self.assertEqual("error", hub.text(2)[0])
        hub.end(1)
        hub.end(2)
        hub.request(1, is_asked_for=True)
        self.assertEqual([1], work(hub, 3))
        self.assertEqual(GREEN, hub.text(2))

    # The first head fails during the test of the second, which contains it. That test stops, and a Mac gets the third.
    def test_a_test_stops_when_a_head_below_failed(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3), contains={2: {1}})
        macs = hub.start(1, 2)
        self.assertEqual(2, hub.tested_by(2))
        hub.change(1, status=Status("failure", "failed", f"{hub.run_url}/1", Mark.FAILED))
        macs.look()
        self.assertIn(3, (hub.tested_by(1), hub.tested_by(2)))
        self.assertEqual("error", hub.text(2)[0])

    # Another test turns red during the test on the Mac. The result still counts, and no second test follows.
    def test_a_result_stays_when_another_test_fails_during_the_test(self) -> None:
        for mark, shown in ((Mark.PASSED, GREEN), (Mark.FAILED, ("failure", "failed"))):
            hub = FakeHub(waiting(1))
            macs = hub.start(1)
            hub.change(1, tests=TestsState.RED)
            macs.look()
            self.assertEqual(1, hub.tested_by(1))
            hub.finish(macs, 1, mark)
            hub.end(1)
            hub.change(1, tests=TestsState.GREEN, tests_changed=time.time() + 1)
            self.assertEqual(([], shown), (work(hub, 2), hub.text(1)))

    # The head passes while its other tests still run. Their end brings no second test.
    def test_a_result_from_before_the_end_of_the_other_tests_stays(self) -> None:
        hub = FakeHub(waiting(1, TestsState.RUNNING))
        work(hub, 1)
        hub.change(1, tests=TestsState.GREEN, tests_changed=time.time() + 1)
        self.assertEqual([], work(hub, 2))
        self.assertEqual(GREEN, hub.text(1))

    # An incomplete head gets no Mac until its other tests have run again.
    def test_a_head_that_lacks_something_is_tested_after_its_tests_ran_again(self) -> None:
        hub = FakeHub(waiting(1))
        hub.finish(hub.start(1), 1, Mark.INCOMPLETE)
        self.assertEqual(("error", "incomplete"), hub.text(1))
        hub.end(1)
        self.assertEqual([], work(hub, 2))
        hub.change(1, tests_changed=time.time())
        self.assertEqual([1], work(hub, 3))

    # Only the result of a passed test turns a head green, whatever the state of its other tests.
    def test_no_head_is_green_without_a_result(self) -> None:
        for tests in TestsState:
            for mark in set(Mark) - {Mark.PASSED}:
                hub = FakeHub(waiting(1, tests, status=Status("pending", "", f"{FakeHub.run_url}/1", mark)))
                hub.start(1)
                self.assertNotEqual("success", hub.text(1)[0])


# The requests for a Mac.
class RequestCases(unittest.TestCase):
    # The requests of a red head and of an unknown one and the older of two for the same head are canceled at once, and
    # that of the head in test after its result.
    def test_each_request_is_canceled_once_no_head_needs_it(self) -> None:
        hub = FakeHub(waiting(1), waiting(2, TestsState.RED), waiting(3, TestsState.RUNNING))

        for number in (1, 2, 3, 3, 4):
            hub.request(number)

        macs = hub.start(1)
        self.assertEqual([101, 102, 104], sorted(hub.canceled))
        hub.finish(macs, 1)
        self.assertEqual([100, 101, 102, 104], sorted(hub.canceled))

    # Each of many requests in a row ends without a test and is replaced after the wait.
    def test_ended_requests_are_replaced_again_and_again(self) -> None:
        hub = FakeHub(waiting(1))

        for count in range(1, 6):
            hub.request(1, COMPLETED, ASK_SECONDS + 1)
            hub.coordinator().look()
            self.assertEqual(["head1"] * count, hub.asked)

    # A request that just ended or still waits is not replaced, and no request of a red head is.
    def test_no_request_is_replaced_too_early_or_for_a_red_head(self) -> None:
        for status, age in ((COMPLETED, 0), (QUEUED, ASK_SECONDS + 1)):
            hub = FakeHub(waiting(1), waiting(2, TestsState.RED, tests_changed=time.time()))
            hub.request(1, status, age)
            hub.request(2, COMPLETED, ASK_SECONDS + 1)
            hub.coordinator().look()
            self.assertEqual([], hub.asked)

    # A head whose tests ended long ago gets a request, and one whose tests just ended gets none.
    def test_a_head_without_a_request_gets_one(self) -> None:
        for changed, asked in ((time.time(), []), (0, ["head1"])):
            hub = FakeHub(waiting(1, tests_changed=changed))
            hub.coordinator().look()
            self.assertEqual(asked, hub.asked)

    # GitHub refuses to cancel one request and to start another. The look goes on, and the next one tries both again.
    def test_a_refusal_is_tried_again_at_the_next_look(self) -> None:
        hub = FakeHub(waiting(1), waiting(2, TestsState.RED))
        run = hub.request(2)
        macs = hub.coordinator()

        with mock.patch.object(hub, "cancel", side_effect=OUTAGE), mock.patch.object(hub, "ask", side_effect=OUTAGE):
            self.assertTrue(macs.look())

        self.assertEqual(([], []), (hub.canceled, hub.asked))
        macs.look()
        self.assertEqual(([run], ["head1"]), (hub.canceled, hub.asked))

    # The coordinator stays for a head that a Mac may still test, and not for a canceled, red or failed one.
    def test_the_coordinator_stays_as_long_as_a_head_waits(self) -> None:
        lost = Status("pending", "", f"{FakeHub.run_url}/100", Mark.LOST)
        failed = Status("failure", "", f"{FakeHub.run_url}/100", Mark.FAILED)

        for stays, fields in ((True, {}), (True, {"tests": TestsState.RUNNING}), (True, {"status": lost}),
            (False, {"tests": TestsState.CANCELED}), (False, {"tests": TestsState.RED}), (False, {"status": failed})):
            hub = FakeHub(waiting(1, **fields))
            hub.request(1)
            self.assertEqual(stays, hub.coordinator().look())


if __name__ == "__main__":
    unittest.main()