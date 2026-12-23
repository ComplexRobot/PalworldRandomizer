# The cases of the list that all Macs share: its order, the claims, what a failed head does to those above it, the
# requests for a Mac and what the pull requests show. They run on fake_hub.py in the place of GitHub.
import math
import threading
import time
import unittest
from collections import Counter

from display import status_of
from entry import Entry
from fake_hub import IN_PROGRESS, FakeHub
from kind import Kind
from mac_job import MacJob
from mac_request import CANCELED, COMPLETED, QUEUED, SUCCESS, WITHDRAWN, MacRequest
from pull_request import PullRequest
from settle import ask_again, settle
from tests_state import TestsState

# How often each race between jobs runs.
ROUNDS = 60
SETTLING_JOB = (999, 1)


# The pull request with the number, whose request is the run of the same number and waits.
def waiting(number: int, tests: TestsState = TestsState.GREEN, **fields: object) -> PullRequest:
    return PullRequest(number, f"head{number}", tests=tests, **{"request": MacRequest(number, QUEUED), **fields})


# The job of the run with the number, which has time for every test.
def job_of(hub: FakeHub, run: int) -> MacJob:
    return MacJob(hub, (run, 1), math.inf)


# A result as test_head.py hands it over.
def result(kind: Kind, description: str = "text") -> Entry:
    return Entry(kind, 0, 0, 0, description, "https://log")


# Lets the job of the run test every head that it gets, and returns their numbers. Those in failing fail.
def work(hub: FakeHub, run: int, failing: tuple[int, ...] = ()) -> list[int]:
    job = job_of(hub, run)
    tested = []

    while taken := job.take():
        pull_request, place, _ = taken
        tested.append(pull_request.number)
        job.report(pull_request.head, place, result(Kind.FAILED if pull_request.number in failing else Kind.PASSED))

    hub.end((run, 1))
    return tested


# What each pull request shows, by its number: the state and the text.
def shown(hub: FakeHub) -> dict[int, tuple[str, str]]:
    return {number: (found.shown.state, found.shown.description) for number, found in hub.pull_requests.items()}


class OrderCases(unittest.TestCase):
    def test_green_goes_before_running_and_no_other_is_tested(self) -> None:
        hub = FakeHub([waiting(1, TestsState.RUNNING), waiting(2, TestsState.RED), waiting(3),
            waiting(4, TestsState.CANCELED), waiting(5, is_draft=True), waiting(6, is_fork=True),
            waiting(7, TestsState.MISSING), waiting(9)])
        self.assertEqual([3, 9, 1], work(hub, 1))

    def test_a_job_does_not_prefer_the_pull_request_that_asked_for_it(self) -> None:
        self.assertEqual([2, 1], work(FakeHub([waiting(1, TestsState.RUNNING), waiting(2)]), 1))

    def test_those_that_others_contain_go_first(self) -> None:
        hub = FakeHub([waiting(1), waiting(2), waiting(3), waiting(4)], {1: [2, 3], 2: [3]})
        self.assertEqual([3, 4, 2, 1], work(hub, 1))

    def test_a_second_job_prefers_a_head_above_no_untested_one(self) -> None:
        hub = FakeHub([waiting(1), waiting(2), waiting(3)], {2: [1]})
        first, second = job_of(hub, 1).take(), job_of(hub, 2).take()
        self.assertEqual([1, 3], [first[0].number, second[0].number])

    def test_a_head_that_becomes_ready_during_a_test_is_taken_next(self) -> None:
        hub = FakeHub([waiting(1)])
        job = job_of(hub, 1)
        _, place, _ = job.take()
        hub.pull_requests[2] = waiting(2)
        job.report("head1", place, result(Kind.PASSED))
        self.assertEqual(2, job.take()[0].number)

    def test_a_head_whose_request_got_no_mac_is_tested_by_the_mac_of_another(self) -> None:
        hub = FakeHub([waiting(1), waiting(2, request=MacRequest(2, COMPLETED, WITHDRAWN)), waiting(3, request=None),
            waiting(4, request=MacRequest(4, COMPLETED, CANCELED))])
        self.assertEqual([1, 2, 3, 4], work(hub, 1))

    def test_a_job_without_time_takes_nothing(self) -> None:
        self.assertIsNone(MacJob(FakeHub([waiting(1)]), (1, 1), time.time() - 1).take())


class FailureCases(unittest.TestCase):
    def test_those_above_a_failed_head_are_not_tested_and_name_it(self) -> None:
        hub = FakeHub([waiting(1), waiting(2), waiting(3), waiting(4)], {2: [1], 3: [2, 1]})
        self.assertEqual([1, 4], work(hub, 1, failing=(1,)))
        contains = ("error", "Contains the head of #1, which failed on macOS")
        self.assertEqual({1: ("failure", "text"), 2: contains, 3: contains, 4: ("success", "text")}, shown(hub))

    def test_a_passed_head_waits_for_the_one_below_and_loses_its_result_when_that_fails(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)], {2: [1]})
        lower, upper = job_of(hub, 1), job_of(hub, 2)
        _, lower_place, _ = lower.take()
        _, upper_place, _ = upper.take()
        upper.report("head2", upper_place, result(Kind.PASSED))
        self.assertEqual(("pending", "Passed. Waits for #1, whose head it contains"), shown(hub)[2])
        lower.report("head1", lower_place, result(Kind.FAILED))
        self.assertEqual(("error", "Contains the head of #1, which failed on macOS"), shown(hub)[2])

    def test_a_test_stops_when_its_result_no_longer_matters(self) -> None:
        hub = FakeHub([waiting(1), waiting(2), waiting(3, TestsState.RED)], {2: [1]})
        self.assertIsNone(hub.snapshot().reason_to_stop("head2"))
        hub.append("head1", 1, result(Kind.FAILED))
        self.assertEqual("The head contains that of #1, which failed.", hub.snapshot().reason_to_stop("head2"))
        self.assertEqual("Another test of the pull request failed.", hub.snapshot().reason_to_stop("head3"))
        self.assertEqual("The pull request has another head or is closed.", hub.snapshot().reason_to_stop("old"))


# Several jobs that take from the list at the same moment.
class RaceCases(unittest.TestCase):
    # Runs the number of jobs at once on five pull requests, where no test ends before each job has a head. The first
    # job ends during its first test when dies is true. A new job replaces it, as a request that is asked for again.
    # Returns the hub, the numbers of the heads whose test ended and those that each job tested.
    def race(self, jobs: int, dies: bool, has_claims: bool = True) -> tuple[FakeHub, list[int], list[int]]:
        hub = FakeHub([waiting(number) for number in range(1, 6)], {2: [1]}, has_claims)
        start = threading.Barrier(jobs)
        every_job_has_a_head = threading.Barrier(jobs)
        tested, per_job = [], []

        def run_job(run: int) -> None:
            job = job_of(hub, run)
            start.wait()
            count = 0

            while taken := job.take():
                pull_request, place, _ = taken

                if count == 0:
                    every_job_has_a_head.wait()

                if dies and run == 1:
                    break

                tested.append(pull_request.number)
                count += 1
                job.report(pull_request.head, place, result(Kind.PASSED))

            hub.end((run, 1), "failure" if dies and run == 1 else SUCCESS)
            per_job.append(count)

        threads = [threading.Thread(target=run_job, args=(run,)) for run in range(1, jobs + 1)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        for later in range(100, 105):
            ask_again(hub, settle(hub, SETTLING_JOB))
            tested += work(hub, later)

        return hub, tested, per_job

    def test_two_and_three_jobs_test_each_head_once(self) -> None:
        for jobs in (2, 3):
            for _ in range(ROUNDS):
                hub, tested, per_job = self.race(jobs, dies=False)
                self.assertEqual([1, 2, 3, 4, 5], sorted(tested))
                self.assertGreaterEqual(min(per_job), 1)
                self.assertEqual({("success", "text")}, set(shown(hub).values()))

    def test_the_head_of_a_job_that_dies_is_tested_by_another(self) -> None:
        for jobs in (2, 3):
            for _ in range(ROUNDS):
                hub, tested, _ = self.race(jobs, dies=True)
                self.assertEqual([1, 2, 3, 4, 5], sorted(tested))
                self.assertEqual({("success", "text")}, set(shown(hub).values()))

    def test_without_claims_heads_are_tested_twice(self) -> None:
        most = max(max(Counter(self.race(3, dies=False, has_claims=False)[1]).values()) for _ in range(ROUNDS))
        self.assertGreater(most, 1)

    def test_a_late_result_does_not_replace_a_newer_one(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)])
        late = job_of(hub, 1)
        _, place, _ = late.take()
        hub.end((1, 1), "failure")
        ask_again(hub, settle(hub, SETTLING_JOB))
        newer = job_of(hub, 2)
        self.assertEqual("head1", newer.take()[0].head)
        self.assertFalse(late.report("head1", place, result(Kind.FAILED)))
        self.assertTrue(newer.report("head1", place + 1, result(Kind.PASSED)))
        self.assertEqual(("success", "text"), shown(hub)[1])


# The requests for a Mac.
class RequestCases(unittest.TestCase):
    # Settles, asks again and returns the hub.
    def settled(self, *pull_requests: PullRequest) -> FakeHub:
        hub = FakeHub(list(pull_requests))
        ask_again(hub, settle(hub, SETTLING_JOB))
        return hub

    def test_a_request_is_canceled_only_after_the_result(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)])
        job = job_of(hub, 1)
        job.report("head1", job.take()[1], result(Kind.PASSED))
        _, place, _ = job.take()
        settle(hub, SETTLING_JOB)
        self.assertNotIn(2, hub.canceled)
        job.report("head2", place, result(Kind.FAILED))
        self.assertIn(2, hub.canceled)

    def test_requests_of_red_and_old_heads_and_drafts_are_canceled(self) -> None:
        hub = FakeHub([waiting(1, TestsState.RED), waiting(2, is_draft=True), waiting(3),
            waiting(4, TestsState.RUNNING)])
        hub.other_waiting_runs = {50}
        settle(hub, SETTLING_JOB)
        self.assertEqual([1, 2, 50], sorted(hub.canceled))
        self.assertEqual(("error", "Not tested: another test failed"), shown(hub)[1])

    def test_there_are_never_more_waiting_requests_than_pull_requests_that_need_a_mac(self) -> None:
        hub = FakeHub([waiting(number) for number in range(1, 6)])
        hub.other_waiting_runs = {60, 61}
        job = job_of(hub, 1)

        while taken := job.take():
            job.report(taken[0].head, taken[1], result(Kind.PASSED))
            ask_again(hub, settle(hub, SETTLING_JOB))
            snapshot = hub.snapshot()
            self.assertLessEqual(len(snapshot.waiting_runs), len(snapshot.waiting()))

    def test_a_lost_request_is_made_again(self) -> None:
        ended = [*(MacRequest(1, COMPLETED, conclusion) for conclusion in (WITHDRAWN, CANCELED, SUCCESS)), None]

        for request in ended:
            self.assertEqual(["head1"], self.settled(waiting(1, request=request)).asked)

    def test_a_request_that_failed_at_once_is_not_made_again(self) -> None:
        hub = self.settled(waiting(1, request=MacRequest(1, COMPLETED, "failure")))
        self.assertEqual([], hub.asked)
        self.assertEqual("error", shown(hub)[1][0])

    def test_a_head_with_a_result_or_a_red_test_is_not_asked_for(self) -> None:
        ended = MacRequest(1, COMPLETED, WITHDRAWN)
        hub = FakeHub([waiting(1, request=ended), waiting(2, TestsState.RED, request=ended),
            waiting(3, TestsState.MISSING, request=None)])
        hub.append("head1", 1, result(Kind.PASSED))
        ask_again(hub, settle(hub, SETTLING_JOB))
        self.assertEqual([], hub.asked)

    def test_a_head_whose_red_test_turned_green_asks_again(self) -> None:
        hub = self.settled(waiting(1, TestsState.RED))
        self.assertEqual([1], hub.canceled)
        hub.pull_requests[1] = waiting(1, request=hub.pull_requests[1].request)
        ask_again(hub, settle(hub, SETTLING_JOB))
        self.assertEqual((["head1"], ("pending", "Waits for a Mac")), (hub.asked, shown(hub)[1]))

    def test_three_jobs_that_end_during_the_test_give_the_head_up(self) -> None:
        hub = FakeHub([waiting(1)])

        for run in (11, 12, 13):
            self.assertEqual("head1", job_of(hub, run).take()[0].head)
            hub.end((run, 1), "failure")

        self.assertIsNone(job_of(hub, 14).take())
        self.assertEqual("error", shown(hub)[1][0])

    def test_a_request_made_by_hand_after_the_result_tests_the_head_again(self) -> None:
        hub = FakeHub([waiting(1)])
        work(hub, 1, failing=(1,))
        settle(hub, SETTLING_JOB)
        self.assertEqual("failure", shown(hub)[1][0])
        time.sleep(0.01)
        hub.pull_requests[1] = waiting(1, request=MacRequest(2, IN_PROGRESS, "", time.time(), True))
        time.sleep(0.01)
        self.assertEqual([1], work(hub, 2))
        self.assertEqual("success", shown(hub)[1][0])


class DisplayCases(unittest.TestCase):
    # The state and the text that the pull request shows with the entries in its log.
    def display(self, pull_request: PullRequest, *entries: Entry) -> tuple[str, str]:
        hub = FakeHub([pull_request])

        for place, entry in enumerate(entries, 1):
            hub.append(pull_request.head, place, entry)

        status = status_of(hub.snapshot(), pull_request, hub.run_url)
        return status.state, status.description

    def test_a_head_shows_each_state(self) -> None:
        taken = Entry(Kind.TAKEN, 5, 1, 0)
        self.assertEqual(("pending", "Waits for a Mac, while the other tests run"),
            self.display(waiting(1, TestsState.RUNNING)))
        self.assertEqual(("pending", "Waits for a Mac"), self.display(waiting(1)))
        self.assertEqual(("pending", "In test on a Mac"), self.display(waiting(1), taken))
        self.assertEqual(("error", "Not tested: another test failed"), self.display(waiting(1, TestsState.RED), taken))
        self.assertEqual(("success", "text"), self.display(waiting(1, TestsState.RUNNING), taken, result(Kind.PASSED)))
        self.assertEqual(("failure", "text"), self.display(waiting(1), taken, result(Kind.FAILED)))

    def test_no_head_is_green_without_a_result(self) -> None:
        for tests in TestsState:
            for fields in ({}, {"is_draft": True}, {"is_fork": True}, {"request": None}):
                self.assertNotEqual("success", self.display(waiting(1, tests, **fields))[0])


if __name__ == "__main__":
    unittest.main()
