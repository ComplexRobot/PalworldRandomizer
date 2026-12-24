# The cases of the list that all Macs share: its order, the hand-over between the coordinator and the Macs, the end of
# either side, what a failed head does to those above it, the requests for a Mac and what the pull requests show. They
# run on a stand-in for GitHub.
import contextlib
import io
import subprocess
import time
import unittest
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from tempfile import NamedTemporaryFile
from unittest import mock

import context
import coordinator
import next_head
import test_head
from board import Board
from coordinator import ASK_SECONDS, LOST_SECONDS, PUBLICATION, SCRIPT_ENDED, Coordinator
from mac_run import COMPLETED, IN_PROGRESS, MacRun
from mark import Mark
from pull_request import PullRequest
from result import read_result, write_result
from status import Status
from tests_state import TestsState

QUEUED = "queued"
OUTAGE = subprocess.CalledProcessError(1, "gh", "", "HTTP 502")

# The state and the text that a pull request shows at the end of its way through the Macs.
GREEN = ("success", "Passed")


# Holds what the coordinator and the Macs read and write. Contains names the numbers of the pull requests whose heads
# each number contains.
class FakeHub:
    run_url = "https://github.com/owner/repo/actions/runs"

    # Holds the pull requests and no run.
    def __init__(self, *found: PullRequest, contains: dict[int, set[int]] | None = None) -> None:
        self.found = {each.head: each for each in found}
        self.mac_runs: dict[int, MacRun] = {}
        self.results: dict[str, tuple[Mark, bool, str]] = {}
        self.shown: list[tuple[str, Status]] = []
        self.canceled: list[int] = []
        self.asked: list[str] = []
        self.published: set[int] = set()
        self._contains = contains or {}

    # Adds a run that asks for a Mac for the pull request, which is as old as the seconds say.
    def request(self, number: int, status: str = QUEUED, age: float = 0, is_asked_for: bool = False) -> None:
        run = 100 + len(self.mac_runs)
        self.mac_runs[run] = MacRun(run, f"head{number}", status, time.time() - age, is_asked_for)

    # Adds the Macs of the runs.
    def add_macs(self, *runs: int) -> None:
        self.mac_runs |= {run: MacRun(run, "", IN_PROGRESS, 0) for run in runs}

    # Ends the run.
    def end(self, run: int) -> None:
        self.mac_runs[run] = replace(self.mac_runs[run], status=COMPLETED)

    # Changes the pull request with the number.
    def change(self, number: int, **fields: object) -> None:
        self.found[f"head{number}"] = replace(self.found[f"head{number}"], **fields)

    # What the pull request with the number shows: the state and the text.
    def text(self, number: int) -> tuple[str, str]:
        status = self.found[f"head{number}"].status
        return status.state, status.description

    # The number of the pull request that the Mac of the run tests, or None.
    def tested_by(self, run: int) -> int | None:
        return next((each.number for each in self.found.values() if each.is_tested_by(run)), None)

    # Lets the Mac of the run hand over the result of the head that it tests.
    def hand_over(self, run: int, mark: Mark = Mark.PASSED, is_last: bool = False, text: str = "") -> None:
        self.results[f"head{self.tested_by(run)}"] = mark, is_last, text or mark.value

    # Lets the time pass after which a lost head is free again.
    def age_status(self, number: int) -> None:
        status = self.found[f"head{number}"].status
        self.change(number, status=replace(status, written=status.written - LOST_SECONDS - 1))

    # The rest are the methods of GitHubHub.
    def runs(self) -> list[MacRun]:
        return list(self.mac_runs.values())

    # The open pull requests.
    def pull_requests(self) -> list[PullRequest]:
        return list(self.found.values())

    # The pull requests with the heads that each one contains.
    def board(self) -> Board:
        return Board(dict(self.found), {each.head: {f"head{number}" for number in self._contains.get(each.number, ())}
            for each in self.found.values()})

    # Whether the run has ended.
    def has_ended(self, run: int) -> bool:
        return self.mac_runs[run].has_ended

    # The number of the publication when the Tests run has one, or None.
    def artifact(self, run: int, name: str) -> int | None:
        return 1 if run in self.published and name == test_head.PUBLICATION else None

    # What a Mac handed over for the pull request, or None. Each result comes once.
    def result(self, found: PullRequest) -> tuple[Status, bool] | None:
        handed = self.results.pop(found.head, None)
        address = f"{self.run_url}/{found.status.run}/artifacts/1"
        return read_result(write_result(handed[0], handed[2], handed[1]), address) if handed else None

    # Gives the head the status, and keeps it in shown.
    def show(self, head: str, status: Status) -> None:
        self.shown.append((head, status))
        self.found[head] = replace(self.found[head], status=Status.read(status.state, status.description, status.url,
            time.time()))

    # Ends the run, and keeps it in canceled.
    def cancel(self, run: int) -> None:
        self.canceled.append(run)
        self.end(run)

    # Keeps the head in asked.
    def ask(self, head: str, _: MacRun | None) -> None:
        self.asked.append(head)


# The pull request with the number.
def waiting(number: int, tests: TestsState = TestsState.GREEN, **fields: object) -> PullRequest:
    return PullRequest(number, f"head{number}", "main", number, **{"tests": tests, "tests_changed": 0,
        "status": Status(), **fields})


# Lets the Mac of the run test every head that it gets, and returns their numbers in order. Those in failing fail.
def work(hub: FakeHub, run: int, failing: tuple[int, ...] = ()) -> list[int]:
    hub.add_macs(run)
    macs = Coordinator(hub)
    macs.look()
    numbers = []

    while (number := hub.tested_by(run)) is not None:
        numbers.append(number)
        hub.hand_over(run, Mark.FAILED if number in failing else Mark.PASSED)
        macs.look()

    hub.end(run)
    return numbers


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
        hub.add_macs(1)

        with mock.patch.object(hub, "artifact", side_effect=[OUTAGE, 1]):
            Coordinator(hub).look()

        self.assertEqual(2, hub.tested_by(1))

    # Two Macs get different heads. After each result comes the next head, also one that is new.
    def test_macs_share_the_list_and_take_what_comes_later(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3))
        hub.add_macs(1, 2)
        macs = Coordinator(hub)
        macs.look()
        self.assertEqual((1, 2), (hub.tested_by(1), hub.tested_by(2)))
        hub.found["head4"] = waiting(4)
        hub.hand_over(2)
        macs.look()
        self.assertEqual((1, 3), (hub.tested_by(1), hub.tested_by(2)))
        hub.hand_over(1)
        macs.look()
        self.assertEqual((4, 3, GREEN), (hub.tested_by(1), hub.tested_by(2), hub.text(1)))

    # A Mac that hands over its last result gets no head. The one that is left goes to the next Mac.
    def test_a_mac_without_time_gets_no_further_head(self) -> None:
        hub = FakeHub(waiting(1), waiting(2))
        hub.add_macs(1)
        macs = Coordinator(hub)
        macs.look()
        hub.hand_over(1, is_last=True)
        macs.look()
        self.assertEqual((None, GREEN), (hub.tested_by(1), hub.text(1)))
        hub.end(1)
        macs.look()
        hub.add_macs(1)
        macs.look()
        self.assertEqual(2, hub.tested_by(1))


# The end of one side while the other goes on, and faults of GitHub or the Mac.
class DeathCases(unittest.TestCase):
    # A second coordinator shows nothing anew, and takes the result that the first one waited for.
    def test_the_next_coordinator_goes_on_from_the_statuses(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3))
        hub.add_macs(1, 2)
        Coordinator(hub).look()
        before = len(hub.shown)
        Coordinator(hub).look()
        self.assertEqual(before, len(hub.shown))
        hub.hand_over(1)
        Coordinator(hub).look()
        self.assertEqual((3, 2, GREEN), (hub.tested_by(1), hub.tested_by(2), hub.text(1)))

    # The Mac of the first head ends without a result. The head waits, and another Mac tests it after the second one.
    def test_the_head_of_a_mac_that_dies_goes_to_another(self) -> None:
        hub = FakeHub(waiting(1), waiting(2))
        hub.add_macs(1)
        Coordinator(hub).look()
        hub.end(1)
        Coordinator(hub).look()
        self.assertEqual(("pending",
            "Waits for a Mac. The last one gave no result. Macs that ended during its test: 1"), hub.text(1))
        self.assertEqual([2, 1], work(hub, 2))
        self.assertEqual(GREEN, hub.text(1))

    # A fault loses the result. The same Mac gets the other head, and another Mac tests the lost one.
    def test_a_fault_is_no_result_and_leaves_the_head_to_another_mac(self) -> None:
        hub = FakeHub(waiting(1), waiting(2))
        hub.add_macs(1)
        macs = Coordinator(hub)
        macs.look()
        hub.hand_over(1, Mark.LOST)
        macs.look()
        self.assertEqual((2, "pending"), (hub.tested_by(1), hub.text(1)[0]))
        hub.hand_over(1)
        macs.look()
        self.assertIsNone(hub.tested_by(1))
        self.assertEqual([1], work(hub, 2))

    # A Mac loses the only head. A new Mac is asked for only after the wait, and the run may get the head again.
    def test_a_repeated_run_gets_the_head_that_it_lost_after_the_wait(self) -> None:
        hub = FakeHub(waiting(1))
        hub.request(1, IN_PROGRESS, ASK_SECONDS + 1)
        Coordinator(hub).look()
        hub.hand_over(100, Mark.LOST)
        Coordinator(hub).look()
        hub.end(100)
        Coordinator(hub).look()
        self.assertEqual([], hub.asked)
        hub.age_status(1)
        Coordinator(hub).look()
        self.assertEqual(["head1"], hub.asked)
        self.assertTrue(hub.found["head1"].is_open_to(100))
        self.assertEqual([1], work(hub, 100))
        self.assertEqual(GREEN, hub.text(1))

    # Three Macs in a row end during the test of a head, or their script does. The head gets no further Mac until
    # somebody asks for one.
    def test_a_head_that_ends_three_macs_gets_no_further_one_until_somebody_asks(self) -> None:
        self.assertIn(SCRIPT_ENDED, Path(__file__).with_name("test_head.py").read_text(encoding="utf-8"))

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
        hub.add_macs(run)
        Coordinator(hub).look()
        self.assertEqual(1, hub.tested_by(run))
        lose(hub, run)
        Coordinator(hub).look()
        hub.end(run)
        hub.age_status(1)
        Coordinator(hub).look()

    # GitHub fails at the result of the first head, which stays with its Mac. The second gets its result, and the third
    # a Mac.
    def test_an_error_with_one_head_keeps_its_status_and_does_not_stop_the_others(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3))
        hub.add_macs(1, 2)
        macs = Coordinator(hub)
        macs.look()
        hub.hand_over(2)
        result = hub.result

        # Fails for the first pull request and gives the result of the others.
        def fail_for_first(found: PullRequest) -> tuple[Status, bool] | None:
            if found.number == 1:
                raise OUTAGE

            return result(found)

        with mock.patch.object(hub, "result", side_effect=fail_for_first):
            self.assertTrue(macs.look())

        self.assertEqual((1, 3, GREEN), (hub.tested_by(1), hub.tested_by(2), hub.text(2)))

    # Two looks fail, and the coordinator looks on until nothing is left to do.
    def test_an_outage_is_waited_out(self) -> None:
        macs = Coordinator(FakeHub())

        with mock.patch.object(coordinator, "LOOK_SECONDS", 0), \
            mock.patch.object(macs, "look", side_effect=[True, OUTAGE, OUTAGE, True, False]) as look:
            self.assertFalse(macs.work(time.time() + 60))

        self.assertEqual(5, look.call_count)

    # Without any time the coordinator returns that something is left.
    def test_a_coordinator_at_its_limit_says_that_a_mac_works(self) -> None:
        self.assertTrue(Coordinator(FakeHub()).work(0))


# How a Mac gets its next head.
class NextCases(unittest.TestCase):
    # Gives each case a Mac that just started and no pause between two looks.
    def setUp(self) -> None:
        state = NamedTemporaryFile()
        self.addCleanup(state.close)

        for patch in (mock.patch.object(context, "STATE", Path(state.name)),
            mock.patch.object(next_head, "POLL_SECONDS", 0.01)):
            patch.start()
            self.addCleanup(patch.stop)

    # The Mac of run 2 gets the head whose status names this run, and does not get it twice.
    def test_a_mac_gets_only_what_names_its_run(self) -> None:
        hub = FakeHub(waiting(1), waiting(2))
        hub.add_macs(1, 2)
        Coordinator(hub).look()
        found = next_head.wait(hub, 2, "", 1)
        self.assertEqual(2, found.number)
        self.assertIsNone(next_head.wait(hub, 2, found.test_name, 0.05))

    # No head is open to a Mac, and then one is, but the time to start a test is over.
    def test_a_mac_ends_when_no_head_waits_or_no_time_is_left(self) -> None:
        contains_failed = waiting(2, status=Status("error", "Contains the head of #1, which failed on macOS"))
        self.assertIsNone(next_head.wait(FakeHub(waiting(1, TestsState.RED), contains_failed), 1, "", 60))

        with mock.patch.object(context, "LAST_START_MINUTES", -1):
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
        hub.add_macs(1, 2)
        macs = Coordinator(hub)
        macs.look()
        hub.hand_over(2)
        macs.look()
        self.assertEqual(("pending", "Passed. Waits for #1, whose head it contains"), hub.text(2))
        hub.hand_over(1, Mark.FAILED)
        macs.look()
        self.assertEqual("error", hub.text(2)[0])
        hub.end(1)
        hub.end(2)
        hub.request(1, is_asked_for=True)
        self.assertEqual([1], work(hub, 3))
        self.assertEqual(GREEN, hub.text(2))

    # The first head fails during the test of the second, which contains it. That test stops, and a Mac gets the third.
    def test_a_test_stops_when_a_head_below_failed(self) -> None:
        hub = FakeHub(waiting(1), waiting(2), waiting(3), contains={2: {1}})
        hub.add_macs(1, 2)
        macs = Coordinator(hub)
        macs.look()
        self.assertEqual(2, hub.tested_by(2))
        hub.change(1, status=Status("failure", "failed", f"{hub.run_url}/1", Mark.FAILED))
        macs.look()
        self.assertIn(3, (hub.tested_by(1), hub.tested_by(2)))
        self.assertEqual("error", hub.text(2)[0])

    # Another test turns red during the test on the Mac. The result still counts, and no second test follows.
    def test_a_result_stays_when_another_test_fails_during_the_test(self) -> None:
        for mark, shown in ((Mark.PASSED, GREEN), (Mark.FAILED, ("failure", "failed"))):
            hub = FakeHub(waiting(1))
            hub.add_macs(1)
            macs = Coordinator(hub)
            macs.look()
            hub.change(1, tests=TestsState.RED)
            macs.look()
            self.assertEqual(1, hub.tested_by(1))
            hub.hand_over(1, mark)
            macs.look()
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
        hub.add_macs(1)
        macs = Coordinator(hub)
        macs.look()
        hub.hand_over(1, Mark.INCOMPLETE)
        macs.look()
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
                hub.add_macs(1)
                Coordinator(hub).look()
                self.assertNotEqual("success", hub.text(1)[0])


# The requests for a Mac.
class RequestCases(unittest.TestCase):
    # The requests of a red head and of an unknown one and a second one for the same head are canceled. That of the
    # tested head stays until the result.
    def test_a_request_is_canceled_only_after_the_result_or_a_red_test(self) -> None:
        hub = FakeHub(waiting(1), waiting(2, TestsState.RED), waiting(3, TestsState.RUNNING))

        for number in (1, 2, 3, 3, 4):
            hub.request(number)

        hub.add_macs(1)
        macs = Coordinator(hub)
        macs.look()
        self.assertEqual([101, 102, 104], sorted(hub.canceled))
        hub.hand_over(1)
        macs.look()
        self.assertEqual([100, 101, 102, 104], sorted(hub.canceled))

    # A request that ended without a test is replaced after the wait, but not for a red head.
    def test_an_ended_request_is_replaced_without_a_limit(self) -> None:
        for status, age, asked in ((COMPLETED, ASK_SECONDS + 1, ["head1"]), (COMPLETED, 0, []),
            (QUEUED, ASK_SECONDS + 1, [])):
            hub = FakeHub(waiting(1), waiting(2, TestsState.RED, tests_changed=time.time()))
            hub.request(1, status, age)
            hub.request(2, status, age)
            Coordinator(hub).look()
            self.assertEqual(asked, hub.asked)

    # A head whose tests ended long ago gets a request, and one whose tests just ended gets none.
    def test_a_head_without_a_request_gets_one(self) -> None:
        for changed, asked in ((time.time(), []), (0, ["head1"])):
            hub = FakeHub(waiting(1, tests_changed=changed))
            Coordinator(hub).look()
            self.assertEqual(asked, hub.asked)

    # The coordinator stays for a head that a Mac may still test, and not for a canceled, red or failed one.
    def test_the_coordinator_stays_as_long_as_a_head_waits(self) -> None:
        lost = Status("pending", "", f"{FakeHub.run_url}/1", Mark.LOST)
        failed = Status("failure", "", f"{FakeHub.run_url}/1", Mark.FAILED)

        for stays, fields in ((True, {}), (True, {"tests": TestsState.RUNNING}), (True, {"status": lost}),
            (False, {"tests": TestsState.CANCELED}), (False, {"tests": TestsState.RED}), (False, {"status": failed})):
            hub = FakeHub(waiting(1, **fields))
            hub.request(1)
            self.assertEqual(stays, Coordinator(hub).look())


if __name__ == "__main__":
    unittest.main()