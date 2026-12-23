# The cases of the list that all Macs share: its order, the claims, the end of either side, what a failed head does to
# those above it, the requests for a Mac and what the pull requests show. They run on fake_hub.py in place of GitHub.
import math
import threading
import time
import unittest
from collections import Counter
from unittest import mock

import mac_job
from display import status_of
from entry import Entry
from fake_hub import IN_PROGRESS, FakeHub, result_of
from kind import Kind
from mac_job import MacJob
from mac_request import CANCELED, COMPLETED, QUEUED, SUCCESS, WITHDRAWN, MacRequest
from pull_request import PullRequest
from settle import ask_again, settle
from snapshot import PAUSE_SECONDS
from task import Task, end_of, next_task
from tests_state import TestsState
from wait_task import NoTask, wait

# How often each race between jobs runs.
ROUNDS = 40
SETTLING_JOB = (999, 1)
FAILURE = "failure"


# Lets the Linux side look without a pause between two looks.
def setUpModule() -> None:
    patch = mock.patch.object(mac_job, "LOOK_SECONDS", 0)
    patch.start()
    unittest.addModuleCleanup(patch.stop)


# The pull request with the number, whose request is the run of the same number and waits.
def waiting(number: int, tests: TestsState = TestsState.GREEN, **fields: object) -> PullRequest:
    return PullRequest(number, f"head{number}", tests=tests, **{"request": MacRequest(number, QUEUED), **fields})


# The Linux side of the job of the run with the number, which has time for every test.
def job_of(hub: FakeHub, run: int, last_start: float = math.inf) -> MacJob:
    hub.live_jobs.add((run, 1))
    return MacJob(hub, (run, 1), last_start, math.inf)


# Lets the job of the run test every head that it gets, and returns the numbers of those that got a result. Those in
# failing fail.
def work(hub: FakeHub, run: int, failing: tuple[int, ...] = ()) -> list[int]:
    before = len(hub.tested)
    hub.mac = lambda task: result_of(Kind.FAILED if task.entry.number in failing else Kind.PASSED)
    job_of(hub, run).work()
    hub.end((run, 1))
    return hub.tested[before:]


# What each pull request shows, by its number: the state and the text.
def shown(hub: FakeHub) -> dict[int, tuple[str, str]]:
    return {number: (found.shown.state, found.shown.description) for number, found in hub.pull_requests.items()}


# Settles, asks again and returns the hub.
def settled(hub: FakeHub) -> FakeHub:
    ask_again(hub, settle(hub, SETTLING_JOB))
    return hub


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
        self.assertEqual([3, 2, 1, 4], work(hub, 1))

    def test_a_second_job_prefers_a_head_above_no_untested_one(self) -> None:
        hub = FakeHub([waiting(1), waiting(2), waiting(3)], {2: [1]})
        first, second = job_of(hub, 1).take(), job_of(hub, 2).take()
        self.assertEqual(["head1", "head3"], [first[0].head, second[0].head])

    def test_a_head_that_becomes_ready_during_a_test_is_taken_next(self) -> None:
        hub = FakeHub([waiting(1)])

        def mac(task: Task) -> Entry:
            hub.pull_requests.setdefault(2, waiting(2))
            return result_of(Kind.PASSED)

        hub.mac = mac
        job_of(hub, 1).work()
        self.assertEqual([1, 2], hub.tested)

    def test_a_head_whose_request_got_no_mac_is_tested_by_the_mac_of_another(self) -> None:
        requests = [MacRequest(2, COMPLETED, conclusion) for conclusion in (WITHDRAWN, CANCELED, FAILURE)]
        hub = FakeHub([waiting(number, request=request) for number, request in enumerate([None, *requests], 1)])
        self.assertEqual([1, 2, 3, 4], work(hub, 9))

    def test_a_job_without_time_takes_nothing(self) -> None:
        self.assertIsNone(job_of(FakeHub([waiting(1)]), 1, time.time() - 1).take())


# The end of one side while the other goes on, and faults of GitHub or the Mac.
class DeathCases(unittest.TestCase):
    def test_the_linux_side_frees_the_head_and_ends_when_the_mac_ends_without_a_result(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)])

        def mac(_: Task) -> None:
            hub.end((1, 1), FAILURE)

        hub.mac = mac
        job_of(hub, 1).work()
        self.assertEqual([Kind.TAKEN, Kind.FAULT], [entry.kind for entry in hub.log_entries["head1"]])
        self.assertNotIn("head2", hub.log_entries)
        self.assertEqual(("pending", "Waits for a Mac. Tries without a result: 1"), shown(hub)[1])
        self.assertEqual(["head1"], settled(hub).asked)
        self.assertEqual([2, 1], work(hub, 2))
        self.assertEqual({("success", "text")}, set(shown(hub).values()))

    def test_the_linux_side_gives_up_a_mac_that_has_a_head_for_too_long(self) -> None:
        hub = FakeHub([waiting(1)])
        hub.mac = lambda _: None
        hub.live_jobs.add((1, 1))
        MacJob(hub, (1, 1), math.inf, 0.05).work()
        self.assertEqual("pending", shown(hub)[1][0])
        self.assertEqual([1], work(hub, 2))

    def test_the_mac_ends_when_the_linux_side_never_started_or_died(self) -> None:
        for hub in (FakeHub([waiting(1)]), FakeHub([waiting(1), waiting(2)])):
            job = job_of(hub, 1)
            task = job.take()[0] if 2 in hub.pull_requests else None

            with mock.patch("wait_task.POLL_SECONDS", 0.01), self.assertRaises(NoTask):
                wait(hub, (1, 1), task.name if task else "", 0.05)

            hub.end((1, 1), FAILURE)
            settled(hub)
            self.assertEqual("pending", shown(hub)[1][0])
            self.assertEqual(sorted(hub.pull_requests), sorted(work(hub, 2)))

    def test_the_mac_gets_only_what_was_handed_to_it_and_learns_of_the_end(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)])
        first, second = job_of(hub, 1), job_of(hub, 2)
        task = first.take()[0]
        second.take()
        self.assertEqual(task, wait(hub, (1, 1), "", 1))
        self.assertIsNone(next_task(hub.logs(), (1, 1), task.name))
        self.assertIsNone(next_task(hub.logs(), (1, 2), ""))
        hub.append(end_of((1, 1)), 1, Entry(Kind.ENDED, 1, 1, 0))
        self.assertIsNone(wait(hub, (1, 1), task.name, 1))

    def test_a_fault_leaves_the_head_to_another_mac(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)])
        hub.mac = lambda task: result_of(Kind.FAULT if task.entry.number == 1 else Kind.PASSED)
        job_of(hub, 1).work()
        hub.end((1, 1))
        self.assertEqual([1, 2], hub.tested)
        self.assertEqual("pending", shown(hub)[1][0])
        self.assertEqual([1], work(hub, 2))
        self.assertEqual("success", shown(hub)[1][0])

    def test_a_failed_look_at_github_does_not_end_the_test(self) -> None:
        hub = FakeHub([waiting(1)])
        answers = iter([OSError("no network"), result_of(Kind.PASSED)])

        def mac(_: Task) -> Entry:
            answer = next(answers)

            if isinstance(answer, OSError):
                raise answer

            return answer

        hub.mac = mac
        job_of(hub, 1).work()
        self.assertEqual("success", shown(hub)[1][0])


class FailureCases(unittest.TestCase):
    def test_those_above_a_failed_head_are_not_tested_and_name_it(self) -> None:
        hub = FakeHub([waiting(1), waiting(2), waiting(3), waiting(4)], {2: [1], 3: [2, 1]})
        self.assertEqual([1, 4], work(hub, 1, failing=(1,)))
        contains = ("error", "Contains the head of #1, which failed on macOS")
        self.assertEqual({1: ("failure", "text"), 2: contains, 3: contains, 4: ("success", "text")}, shown(hub))

    def test_those_above_a_failed_head_are_tested_when_it_turns_green(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)], {2: [1]})
        work(hub, 1, failing=(1,))
        self.assertEqual("error", shown(hub)[2][0])
        time.sleep(0.01)
        hub.pull_requests[1] = waiting(1, request=MacRequest(3, IN_PROGRESS, "", time.time(), True))
        time.sleep(0.01)
        settle(hub, SETTLING_JOB)
        self.assertEqual(("pending", "Waits for a Mac"), shown(hub)[2])
        self.assertEqual([1, 2], work(hub, 3))
        self.assertEqual({("success", "text")}, set(shown(hub).values()))

    def test_a_passed_head_waits_for_the_one_below_and_is_not_green_when_that_fails(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)], {2: [1]})
        lower, upper = job_of(hub, 1), job_of(hub, 2)
        lower_task, upper_task = lower.take()[0], upper.take()[0]
        upper.report(upper_task, result_of(Kind.PASSED))
        settle(hub, SETTLING_JOB)
        self.assertEqual(("pending", "Passed. Waits for #1, whose head it contains"), shown(hub)[2])
        lower.report(lower_task, result_of(Kind.FAILED))
        settle(hub, SETTLING_JOB)
        self.assertEqual(("error", "Contains the head of #1, which failed on macOS"), shown(hub)[2])

    def test_a_test_stops_when_its_result_no_longer_matters(self) -> None:
        hub = FakeHub([waiting(1), waiting(2), waiting(3, TestsState.RED)], {2: [1]})
        self.assertIsNone(hub.snapshot().reason_to_stop("head2"))
        hub.append("head1", 1, result_of(Kind.FAILED))
        self.assertEqual("The head contains that of #1, which failed.", hub.snapshot().reason_to_stop("head2"))
        self.assertEqual("Another test of the pull request failed.", hub.snapshot().reason_to_stop("head3"))
        self.assertIsNotNone(hub.snapshot().reason_to_stop("old"))

    def test_a_mac_whose_head_got_a_red_test_gets_the_next_one(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)])

        def mac(task: Task) -> Entry | None:
            if task.entry.number == 2:
                return result_of(Kind.PASSED)

            self.assertTrue(task.is_current(hub.logs()))
            hub.pull_requests[1] = waiting(1, TestsState.RED)
            return None

        hub.mac = mac
        job_of(hub, 1).work()
        self.assertEqual([Kind.TAKEN, Kind.FREED], [entry.kind for entry in hub.log_entries["head1"]])
        self.assertEqual({1: ("error", "Not tested: another test failed"), 2: ("success", "text")}, shown(hub))


# Several jobs that take from the list at the same moment.
class RaceCases(unittest.TestCase):
    # Runs the number of jobs at once on five pull requests, where no test ends before each job has a head. The Mac of
    # the first job ends during its first test when dies is true. Then later jobs work, as requests that are asked for
    # again. Returns the hub.
    def race(self, jobs: int, dies: bool, has_claims: bool = True) -> FakeHub:
        hub = FakeHub([waiting(number) for number in range(1, 6)], {2: [1]}, has_claims)
        every_job_has_a_head = threading.Barrier(jobs)
        seen = set()

        def mac(task: Task) -> Entry | None:
            run = task.entry.run

            if run not in seen:
                seen.add(run)
                every_job_has_a_head.wait()

                if dies and run == 1:
                    hub.end((1, 1), FAILURE)
                    return None

            return result_of(Kind.PASSED)

        hub.mac = mac
        workers = [job_of(hub, run) for run in range(1, jobs + 1)]
        threads = [threading.Thread(target=worker.work) for worker in workers]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        for run in range(1, jobs + 1):
            hub.end((run, 1))

        for later in range(100, 103):
            settled(hub)
            work(hub, later)

        return hub

    def test_two_and_three_jobs_test_each_head_once(self) -> None:
        for jobs in (2, 3):
            for _ in range(ROUNDS):
                hub = self.race(jobs, dies=False)
                self.assertEqual([1, 2, 3, 4, 5], sorted(hub.tested))
                self.assertEqual({("success", "text")}, set(shown(hub).values()))

    def test_the_head_of_a_mac_that_dies_is_tested_by_another(self) -> None:
        for jobs in (2, 3):
            for _ in range(ROUNDS):
                hub = self.race(jobs, dies=True)
                self.assertEqual([1, 2, 3, 4, 5], sorted(hub.tested))
                self.assertEqual({("success", "text")}, set(shown(hub).values()))

    def test_without_claims_heads_are_tested_twice(self) -> None:
        most = max(max(Counter(self.race(3, dies=False, has_claims=False).tested).values()) for _ in range(ROUNDS))
        self.assertGreater(most, 1)

    def test_a_late_result_does_not_replace_a_newer_one(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)])
        late = job_of(hub, 1)
        late_task = late.take()[0]
        hub.end((1, 1), FAILURE)
        newer = job_of(hub, 2)
        newer_tasks = [newer.take()[0], newer.take()[0]]
        late.report(late_task, result_of(Kind.FAILED))
        self.assertEqual({"head1", "head2"}, {task.head for task in newer_tasks})
        self.assertIs(Kind.TAKEN, hub.log_entries["head1"][-1].kind)


# The requests for a Mac.
class RequestCases(unittest.TestCase):
    def test_a_request_is_canceled_only_after_the_result(self) -> None:
        hub = FakeHub([waiting(1), waiting(2)])
        job = job_of(hub, 1)
        job.report(job.take()[0], result_of(Kind.PASSED))
        task = job.take()[0]
        settle(hub, SETTLING_JOB)
        self.assertNotIn(2, hub.canceled)
        job.report(task, result_of(Kind.FAILED))
        settle(hub, SETTLING_JOB)
        self.assertIn(2, hub.canceled)

    def test_requests_of_red_and_old_heads_and_drafts_are_canceled(self) -> None:
        hub = FakeHub([waiting(1, TestsState.RED), waiting(2, is_draft=True), waiting(3),
            waiting(4, TestsState.RUNNING)])
        hub.other_waiting_runs = {50}
        settle(hub, SETTLING_JOB)
        self.assertEqual([1, 2, 50], sorted(hub.canceled))
        self.assertEqual(("error", "Not tested: another test failed"), shown(hub)[1])

    def test_each_waiting_request_belongs_to_a_pull_request_that_needs_a_mac(self) -> None:
        hub = FakeHub([waiting(number) for number in range(1, 6)])
        hub.other_waiting_runs = {60, 61}
        job = job_of(hub, 1)

        while handed := job.take():
            job.report(handed[0], result_of(Kind.PASSED))
            settled(hub)
            snapshot = hub.snapshot()
            self.assertLessEqual(len(snapshot.waiting_runs), len(snapshot.waiting((1, 1))))

    def test_a_lost_request_is_made_again(self) -> None:
        for conclusion in (WITHDRAWN, CANCELED, SUCCESS):
            hub = settled(FakeHub([waiting(1, request=MacRequest(1, COMPLETED, conclusion, time.time()))]))
            self.assertEqual(["head1"], hub.asked)

    def test_a_request_that_failed_is_made_again_after_a_pause(self) -> None:
        for age, asked in ((0, []), (PAUSE_SECONDS + 1, ["head1"])):
            request = MacRequest(1, COMPLETED, FAILURE, time.time() - age)
            hub = settled(FakeHub([waiting(1, request=request)]))
            self.assertEqual((asked, ("pending", "Waits for a Mac")), (hub.asked, shown(hub)[1]))

    def test_the_pause_grows_with_the_tries_without_a_result_and_bars_no_mac(self) -> None:
        for tries, pauses in ((1, 0), (2, 1), (3, 4)):
            for late, asked in ((-1, []), (1, ["head1"])):
                written = time.time() - pauses * PAUSE_SECONDS - late
                hub = FakeHub([waiting(1, request=MacRequest(1, COMPLETED, FAILURE))])

                for place in range(1, 2 * tries, 2):
                    hub.append("head1", place, Entry(Kind.TAKEN, 5, 1, written))
                    hub.append("head1", place + 1, Entry(Kind.FAULT, 5, 1, written))

                self.assertEqual(asked, settled(hub).asked)
                self.assertEqual([1], work(hub, 7))

    def test_a_head_with_a_result_or_a_red_test_is_not_asked_for(self) -> None:
        ended = MacRequest(1, COMPLETED, WITHDRAWN)
        hub = FakeHub([waiting(1, request=ended), waiting(2, TestsState.RED, request=ended),
            waiting(3, TestsState.MISSING, request=ended)])
        hub.append("head1", 1, result_of(Kind.PASSED))
        self.assertEqual([], settled(hub).asked)

    def test_a_head_that_becomes_green_again_or_no_draft_asks_again(self) -> None:
        for before in (waiting(1, TestsState.RED), waiting(1, is_draft=True)):
            hub = settled(FakeHub([before]))
            self.assertEqual([1], hub.canceled)
            hub.pull_requests[1] = waiting(1, request=hub.pull_requests[1].request)
            settled(hub)
            self.assertEqual((["head1"], ("pending", "Waits for a Mac")), (hub.asked, shown(hub)[1]))

    def test_a_request_made_by_hand_after_the_result_tests_the_head_again(self) -> None:
        hub = FakeHub([waiting(1)])
        work(hub, 1, failing=(1,))
        self.assertEqual("failure", shown(hub)[1][0])
        time.sleep(0.01)
        hub.pull_requests[1] = waiting(1, request=MacRequest(2, IN_PROGRESS, "", time.time(), True))
        time.sleep(0.01)
        self.assertEqual([1], work(hub, 2))
        self.assertEqual("success", shown(hub)[1][0])

    def test_a_head_that_lacks_something_is_tested_after_its_tests_ran_again(self) -> None:
        hub = FakeHub([waiting(1)])
        hub.mac = lambda _: result_of(Kind.INCOMPLETE, "Not tested: nothing there")
        job_of(hub, 1).work()
        self.assertEqual(("error", "Not tested: nothing there"), shown(hub)[1])
        self.assertEqual([], work(hub, 2))
        hub.pull_requests[1] = waiting(1, TestsState.RUNNING, tests_changed=time.time() + 1)
        self.assertEqual([], work(hub, 3))
        hub.pull_requests[1] = waiting(1, tests_changed=time.time() - 1)
        self.assertEqual([], work(hub, 4))
        hub.pull_requests[1] = waiting(1, tests_changed=time.time())
        self.assertEqual([1], work(hub, 5))


class DisplayCases(unittest.TestCase):
    # The state and the text that the pull request shows with the entries in its log, while the job (5, 1) goes on.
    def display(self, pull_request: PullRequest, *entries: Entry) -> tuple[str, str]:
        hub = FakeHub([pull_request])
        hub.live_jobs.add((5, 1))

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
        self.assertEqual(("success", "text"),
            self.display(waiting(1, TestsState.RUNNING), taken, result_of(Kind.PASSED)))
        self.assertEqual(("failure", "text"), self.display(waiting(1), taken, result_of(Kind.FAILED)))

    def test_no_head_is_green_without_a_result(self) -> None:
        for tests in TestsState:
            for fields in ({}, {"is_draft": True}, {"is_fork": True}, {"request": None}):
                self.assertNotEqual("success", self.display(waiting(1, tests, **fields))[0])


if __name__ == "__main__":
    unittest.main()