# The cases of how a Mac gets its next head, and of the look before its cleaning. They run on a stand-in for GitHub.
import subprocess
import time
import unittest
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import folders
import next_head
from fake_hub import FakeHub, waiting
from mark import Mark
from pull_request import PullRequest
from status import Status
from tests_state import TestsState

OUTAGE = subprocess.CalledProcessError(1, "gh", "", "HTTP 502")


# The hand-over of a head to a Mac.
class NextHeadCases(unittest.TestCase):
    # Gives each case a Mac that just started and no pause between two looks.
    def setUp(self) -> None:
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state = Path(folder.name, "state.json")

        for patch in (mock.patch.object(folders, "STATE", self.state),
            mock.patch.object(next_head, "POLL_SECONDS", 0.01)):
            patch.start()
            self.addCleanup(patch.stop)

    # The Mac of run 2 gets the head whose status names this run, and does not get it twice.
    def test_a_mac_gets_only_what_names_its_run(self) -> None:
        hub = FakeHub(waiting(1), waiting(2))
        hub.start(1, 2)
        pull_request = next_head.wait(hub, 2, "", 1)
        self.assertEqual(2, pull_request.number)
        self.assertIsNone(next_head.wait(hub, 2, pull_request.test_name, 0.05))

    # Only a red head and one above a failed one are there, and then one that waits, but the time to start a test is
    # over.
    def test_a_mac_ends_when_no_head_waits_or_no_time_is_left(self) -> None:
        self.state.touch()
        contains_failed = waiting(2, status=Status("error", "Contains the head of #1, which failed on macOS"))
        self.assertIsNone(next_head.wait(FakeHub(waiting(1, TestsState.RED), contains_failed), 1, "", 60))

        with mock.patch.object(next_head, "LAST_START_MINUTES", -1):
            self.assertIsNone(next_head.wait(FakeHub(waiting(1)), 1, "", 60))

    # Nobody hands out a head. The Mac looks on after ten failures and ends at its limit.
    def test_a_mac_without_a_coordinator_ends_and_waits_out_an_outage(self) -> None:
        failures = iter([OUTAGE] * 10)

        # Fails as long as a failure is left, and then lists one pull request.
        def answer() -> list[PullRequest]:
            time.sleep(0.01)

            if (failure := next(failures, None)) is not None:
                raise failure

            return [waiting(1)]

        self.assertIsNone(next_head.wait(mock.Mock(pull_requests=answer), 1, "", 0.05))
        self.assertIsNone(next(failures, None))

    # Whether the Mac of run 1 cleans itself after the test of the first head, given what the hub then holds.
    def is_offered(self, change: Callable[[FakeHub], object]) -> bool:
        hub = FakeHub(waiting(1))
        hub.start(1)
        last_test = hub.heads["head1"].test_name
        change(hub)
        return next_head.is_offered(hub, 1, last_test)

    # The Mac cleans itself for a head that waits or that it already got, and when GitHub does not answer.
    def test_a_mac_cleans_itself_for_a_head(self) -> None:
        handed = Status("pending", "", f"{FakeHub.run_url}/1", Mark.TESTING, 9)
        self.assertTrue(self.is_offered(lambda hub: hub.heads.update(head3=waiting(3))))
        self.assertTrue(self.is_offered(lambda hub: hub.heads.update(head3=waiting(3, status=handed))))
        self.assertTrue(next_head.is_offered(mock.Mock(pull_requests=mock.Mock(side_effect=OUTAGE)), 1, ""))

    # The head that the Mac just tested still shows that it is in test. That one, one on another Mac and one that waits
    # after the time to start a test is over are no reason to clean the Mac.
    def test_a_mac_does_not_clean_itself_for_nothing(self) -> None:
        elsewhere = Status("pending", "", f"{FakeHub.run_url}/2", Mark.TESTING, 9)
        self.assertFalse(self.is_offered(lambda _: None))
        self.assertFalse(self.is_offered(lambda hub: hub.heads.update(head3=waiting(3, status=elsewhere))))
        self.state.touch()

        with mock.patch.object(next_head, "LAST_START_MINUTES", -1):
            self.assertFalse(next_head.is_offered(FakeHub(waiting(1)), 1, ""))

    # Somebody starts a Mac for a failed head, and the coordinator starts to look during the wait. Without it the Mac
    # ends at its limit. After its own result it ends at once.
    def test_a_mac_started_by_hand_stays_until_the_old_result_is_gone(self) -> None:
        hub, run = self.start_by_hand()
        self.assertTrue(next_head.is_offered(hub, run, ""))
        self.assertIsNone(next_head.wait(hub, run, "", 0.05))
        self.assertEqual("failure", hub.text(1)[0])
        macs = hub.coordinator()

        with mock.patch.object(time, "sleep", side_effect=lambda _: macs.look()) as sleep:
            pull_request = next_head.wait(hub, run, "", 60)

        self.assertEqual((1, 1), (pull_request.number, sleep.call_count))

        for mark in (Mark.FAILED, Mark.PASSED):
            hub.change(1, status=pull_request.status)
            hub.finish(macs, run, mark)
            self.assert_ends(hub, run, pull_request.test_name)

    # The result is newer than the start, a Tests run asked for the Mac, the head is gone, its Tests run is red, or it
    # contains a failed head.
    def test_a_mac_does_not_stay_for_another_result(self) -> None:
        above_failed = Status("error", "", f"{FakeHub.run_url}/1", Mark.PASSED, time.time() - 60)

        for change in (lambda hub: hub.age_status(1, 0), lambda hub: hub.change(1, tests=TestsState.RED),
            lambda hub: hub.heads.update(head1=waiting(2, status=hub.heads["head1"].status)),
            lambda hub: hub.change(1, status=above_failed)):
            hub, run = self.start_by_hand()
            change(hub)
            self.assert_ends(hub, run)

        self.assert_ends(*self.start_by_hand(is_asked_for=False))

    # A hub with a head that failed a minute ago, and the run of a Mac for it that started half a minute ago.
    def start_by_hand(self, is_asked_for: bool = True) -> tuple[FakeHub, int]:
        failed = Status("failure", "failed", f"{FakeHub.run_url}/1", Mark.FAILED, time.time() - 60)
        hub = FakeHub(waiting(1, status=failed))
        run = hub.request(1, age=30, is_asked_for=is_asked_for)
        hub.add_macs(run)
        return hub, run

    # Checks that the Mac of the run neither cleans itself nor waits.
    def assert_ends(self, hub: FakeHub, run: int, last_test: str = "") -> None:
        self.assertFalse(next_head.is_offered(hub, run, last_test))

        with mock.patch.object(time, "sleep") as sleep:
            self.assertIsNone(next_head.wait(hub, run, last_test, 0.05))

        sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()