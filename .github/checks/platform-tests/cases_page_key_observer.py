# Tests of PageKeyObserver, which measures from the page's reports where a chord went, on scripted reports and with the
# shared cases on the simulated browsers. No live result counts on them.
import itertools
import unittest
from collections.abc import Callable

from browsers.page_key_observer import PageKeyObserver
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from case_fakes.profiles import CHROME_ON_WINDOWS, FIREFOX_ON_MAC, SAFARI_ON_MAC
from case_fakes.reported_page import ReportedPage
from case_fakes.simulated_target import SimulatedTarget
from cases.catalog import cases_for
from cases.key_delivery import KeyDelivery, delivery_of
from cases.key_observation import KeyObservation
from cases.key_press_record import KeyPressRecord
from cases.shortcut import Chord
from cases.target_profile import TargetProfile
from driver.key import Key
from driver.step_failure import StepFailure
from driver.target import Target
from fakes.fake_clock import FakeClock
from fakes.page_messages import PageMessages

NEW_TAB = (Key.CONTROL, "t")

# The chords that the simulated Safari keeps with nothing to show, since they select the page's own tab, the last of
# two, or none.
UNSEEN_CHORDS: frozenset[Chord] = frozenset((Key.COMMAND, digit) for digit in "23456789")

STATE = "2 browser tabs, 1 closed"


# PageKeyObserver on scripted reports of a press of Control+T.
class PageKeyObserverTests(unittest.TestCase):
    # Starts a page that reported nothing.
    def setUp(self) -> None:
        self.reports = PageReports()
        self.messages = PageMessages()
        self.presses = 0

    # Sends the page's next report.
    def send(self, kind: ReportKind, **fields: object) -> None:
        self.reports.receive(self.messages.next(kind, **fields))

    # Reports a keydown of the code and what the page decided about it.
    def key(self, code: str, canceled: bool = False) -> None:
        self.presses += 1
        self.send(ReportKind.KEY_DOWN, Press=self.presses, Code=code)
        self.send(ReportKind.KEY_DECIDED, Press=self.presses, Canceled=canceled)

    # Reports Control down, what between reports, and Control up.
    def within_control(self, between: Callable[[], None]) -> None:
        self.key("ControlLeft")
        between()
        self.send(ReportKind.KEY_UP, Code="ControlLeft")

    # Observes Control+T while press sends the page's reports. The browser is in the state before the press, and in
    # state_after from then on.
    def observe(self, press: Callable[[], None], unseen_chords: frozenset[Chord] = frozenset(),
        state_after: str = STATE) -> KeyObservation:
        states = itertools.chain([STATE], itertools.repeat(state_after))
        return PageKeyObserver(self.reports, FakeClock(), lambda: next(states), unseen_chords).observe(NEW_TAB, press)

    # Requires the delivery and the facts of the observation: received, handled and focused.
    def check(self, observation: KeyObservation, delivery: KeyDelivery, *facts: bool | None) -> None:
        self.assertEqual(facts, (observation.page_received, observation.browser_handled, observation.page_focused))
        self.assertEqual(delivery, delivery_of(NEW_TAB, observation, 1))
        self.assertEqual(STATE, observation.browser_state)

    # The page canceled the key, so the browser left it alone.
    def test_a_canceled_key_is_delivered(self) -> None:
        observation = self.observe(lambda: self.within_control(lambda: self.key("KeyT", canceled=True)))

        self.check(observation, KeyDelivery.DELIVERED, True, False, True)
        self.assertEqual("the page reported ControlLeft down as press 1, press 1 left to the browser, KeyT down as "
            "press 2, press 2 canceled, ControlLeft up", observation.evidence)

    # The page got the key and did not cancel it, so the browser handled it as well.
    def test_a_key_not_canceled_is_handled_by_the_browser_as_well(self) -> None:
        observation = self.observe(lambda: self.within_control(lambda: self.key("KeyT")))

        self.check(observation, KeyDelivery.DELIVERED_AND_HANDLED, True, True, True)

    # The browser kept the key and took the focus, as when it opens a tab.
    def test_a_key_the_browser_kept_takes_the_focus(self) -> None:
        # Reports Control down and the lost focus.
        def press() -> None:
            self.key("ControlLeft")
            self.send(ReportKind.FOCUS_LOST)

        self.check(self.observe(press), KeyDelivery.INTERCEPTED, False, True, False)

    # The browser kept the key and closed the page, whose last report did not get out, as Safari does at times.
    def test_a_page_that_closed_without_its_last_report_kept_no_key(self) -> None:
        observation = self.observe(lambda: self.key("ControlLeft"), state_after="0 browser tabs, 1 closed")

        self.check(observation, KeyDelivery.INTERCEPTED, False, True, False)
        self.assertIn("press 1 left to the browser, and then 0 browser tabs, 1 closed", observation.evidence)

    # The page never saw the key and kept the focus. The browser kept the key when it keeps that chord with nothing to
    # show, and the observation is unknown for any other chord.
    def test_a_key_that_shows_nothing_is_kept_only_for_an_unseen_chord(self) -> None:
        self.check(self.observe(lambda: self.within_control(lambda: None), frozenset({NEW_TAB})),
            KeyDelivery.INTERCEPTED, False, True, True)
        self.check(self.observe(lambda: self.within_control(lambda: None), UNSEEN_CHORDS),
            KeyDelivery.UNKNOWN, False, None, True)

    # A fault: the page got the key and lost the focus over it, as when it fails to cancel a key that leaves its tab.
    def test_a_received_key_that_loses_the_focus_is_a_lost_focus(self) -> None:
        # Reports both keys down and then the lost focus.
        def press() -> None:
            self.key("ControlLeft")
            self.key("KeyT")
            self.send(ReportKind.FOCUS_LOST)

        self.check(self.observe(press), KeyDelivery.FOCUS_LOST, True, True, False)

    # The late report of a letter typed before the chord does not count as the chord's.
    def test_a_late_report_of_an_earlier_key_does_not_count(self) -> None:
        # Reports a T without Control, and then Control alone.
        def press() -> None:
            self.key("KeyT")
            self.within_control(lambda: None)

        self.check(self.observe(press), KeyDelivery.UNKNOWN, False, None, True)

    # A fault: the page reported nothing, one report is missing, or the page lost the focus before the chord. The press
    # fails and names the reports, and no key counts as kept by the browser.
    def test_a_chord_that_the_page_did_not_report_whole_fails(self) -> None:
        # Counts a report of T between those of Control and does not send it.
        def lose_a_report() -> None:
            self.within_control(lambda: self.messages.next(ReportKind.KEY_UP, Code="KeyT"))

        faults = {
            "the page reported nothing": lambda: None,
            "ControlLeft down as press 1, press 1 left to the browser, ControlLeft up": lose_a_report,
            "the page reported focus lost": lambda: self.send(ReportKind.FOCUS_LOST),
        }

        for reported, press in faults.items():
            with self.subTest(reported):
                self.setUp()

                with self.assertRaises(StepFailure) as raised:
                    self.observe(press, frozenset({NEW_TAB}))

                self.assertIn("press Control+T: expected the page's reports of the whole chord within 10.0 seconds",
                    str(raised.exception))
                self.assertIn(reported, str(raised.exception))


# The shared cases with a PageKeyObserver on the reports of the simulated browsers' page.
class CasesWithPageReportsTests(unittest.TestCase):
    # A simulated target whose key observer reads the page's reports.
    def reported_target(self, profile: TargetProfile) -> SimulatedTarget:
        simulated = SimulatedTarget(profile)
        assert simulated.browser is not None
        reports = PageReports()
        app = simulated.app
        simulated.target = Target(ReportedPage(simulated.browser, app, reports), app, app, app)
        simulated.key_observer = PageKeyObserver(reports, simulated.clock, lambda: STATE, UNSEEN_CHORDS)
        return simulated

    # Each case passes, and each press went where the simulated browser itself says it went.
    def test_every_case_reads_each_press_as_the_browser_does(self) -> None:
        # The chord of each press with where it went.
        def deliveries(presses: list[KeyPressRecord]) -> list[tuple[str, KeyDelivery]]:
            return [(press.chord, press.delivery) for press in presses]

        for profile in (CHROME_ON_WINDOWS, FIREFOX_ON_MAC, SAFARI_ON_MAC):
            for case in cases_for(profile):
                with self.subTest(target=profile.name, case=case.name):
                    self.assertEqual(deliveries(SimulatedTarget(profile).run_case(case.name)),
                        deliveries(self.reported_target(profile).run_case(case.name)))
