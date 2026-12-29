# The cases of a head that needs no Mac, alone and beside others. They run on a stand-in for GitHub.
import subprocess
import unittest
from itertools import product
from unittest import mock

import next_head
from board import NOT_NEEDED
from commands import FAULTS
from fake_hub import COORDINATOR_RUN, FakeHub, waiting, work
from mark import Mark
from tests_state import TestsState

LEFT_OUT = ("success", NOT_NEEDED)
GREEN = ("success", "Passed")
RED = ("failure", "failed")
OUTAGE = subprocess.CalledProcessError(128, "git")


# A hub in which the pull requests with the numbers wait, and the first one needs no Mac.
def hub_with(*numbers: int, contains: dict[int, set[int]] | None = None) -> FakeHub:
    hub = FakeHub(*map(waiting, numbers), contains=contains)
    hub.left_out = {numbers[0]}
    return hub


# What the coordinator does with a head that needs no Mac.
class LeftOutCases(unittest.TestCase):
    # The head gets its result whatever the state of its other tests, and no Mac, although one is free. Its request is
    # canceled, no other follows, and the coordinator ends. A click on the status leads to the log of the coordinator.
    def test_a_head_that_needs_no_mac_is_green_at_once(self) -> None:
        for tests in TestsState:
            with self.subTest(tests=tests):
                hub = hub_with(1)
                hub.change(1, tests=tests)
                run = hub.request(1)
                macs = hub.start(1)
                self.assertEqual((LEFT_OUT, None, [run]), (hub.text(1), hub.tested_by(1), hub.canceled))
                self.assertEqual(f"{hub.run_url}/{COORDINATOR_RUN}#passed", hub.heads["head1"].status.url)
                hub.end(1)
                self.assertFalse(macs.look())
                self.assertFalse(hub.coordinator().look())
                self.assertEqual((1, []), (len(hub.shown), hub.asked))

    # The heads above and below pass or fail, and each result stands by itself.
    def test_it_holds_up_no_other_head_and_none_holds_it_up(self) -> None:
        for contains, failing in (({2: {1}}, ()), ({2: {1}}, (2,)), ({1: {2}}, ()), ({1: {2}}, (2,))):
            with self.subTest(contains=contains, failing=failing):
                hub = hub_with(1, 2, contains=contains)
                hub.coordinator().look()
                self.assertEqual((LEFT_OUT, ("pending", "Waits for a Mac")), (hub.text(1), hub.text(2)))
                self.assertEqual([2], work(hub, 1, failing))
                hub.coordinator().look()
                self.assertEqual((LEFT_OUT, RED if failing else GREEN), (hub.text(1), hub.text(2)))

    # GitHub does not give the merges. The head keeps its status and gets no Mac, and the next look decides.
    def test_a_failed_request_leaves_the_head_waiting(self) -> None:
        hub = hub_with(1)
        hub.add_macs(1)
        macs = hub.coordinator()

        with mock.patch.object(hub, "unneeded", side_effect=OUTAGE), self.assertRaises(FAULTS):
            macs.look()

        self.assertEqual([], hub.shown)
        macs.look()
        self.assertEqual(LEFT_OUT, hub.text(1))

    # The base of the pull request changes, and then the head needs a Mac. Its green status stays until the pull request
    # is closed and reopened, which brings a new request. That one stays, and its Mac tests the head.
    def test_a_new_request_decides_afresh_after_the_base_changed(self) -> None:
        hub = hub_with(1)
        hub.request(1, age=90)
        hub.coordinator().look()
        hub.age_status(1, 60)
        hub.change(1, base="other")
        hub.left_out = set()
        hub.coordinator().look()
        self.assertEqual(LEFT_OUT, hub.text(1))
        canceled = [*hub.canceled]
        run = hub.request(1, age=30)
        self.assertTrue(hub.coordinator().look())
        self.assertEqual((("pending", "Waits for a Mac"), canceled), (hub.text(1), hub.canceled))
        self.assertEqual([1], work(hub, run))
        self.assertEqual(GREEN, hub.text(1))

    # A request starts after the decision, either at once, because the coordinator was faster than the start, or when
    # the pull request is reopened. The second decision has the same outcome and is the last one. The head shows nothing
    # else and gets no Mac, although one is free, and the coordinator ends with that Mac.
    def test_the_same_decision_is_made_only_once_more(self) -> None:
        for is_reopened in (False, True):
            with self.subTest(is_reopened=is_reopened):
                hub = hub_with(1)
                hub.change(1, tests=TestsState.GREEN if is_reopened else TestsState.MISSING)
                macs = hub.start(1)
                hub.age_status(1, 60)
                hub.change(1, tests=TestsState.RUNNING)
                run = hub.request(1, age=30)
                macs = hub.coordinator() if is_reopened else macs

                with mock.patch.object(hub, "unneeded", side_effect=hub.unneeded) as decide:
                    looks = [macs.look() for _ in range(3)]

                decided = [each for call in decide.call_args_list for each in call.args[0]]
                self.assertEqual((1, [run], [], None), (len(decided), hub.canceled, hub.asked, hub.tested_by(1)))
                self.assertEqual([LEFT_OUT] * 2, [(status.state, status.description) for _, status in hub.shown])
                hub.end(1)
                self.assertEqual([True, True, True, False], [*looks, macs.look()])

    # Somebody starts a Mac for the head, before or after it got its result. The Mac stays for it and tests it, and the
    # result counts.
    def test_a_mac_started_by_hand_tests_the_head(self) -> None:
        for is_decided, (mark, shown) in product((False, True), ((Mark.PASSED, GREEN), (Mark.FAILED, RED))):
            with self.subTest(is_decided=is_decided, mark=mark):
                hub = hub_with(1)

                if is_decided:
                    hub.coordinator().look()
                    hub.age_status(1, 60)

                run = hub.request(1, age=30, is_asked_for=True)
                self.assertTrue(next_head.is_offered(hub, run, ""))
                macs = hub.start(run)
                self.assertEqual(1, hub.tested_by(run))
                hub.finish(macs, run, mark)
                hub.coordinator().look()
                self.assertEqual(shown, hub.text(1))


if __name__ == "__main__":
    unittest.main()
