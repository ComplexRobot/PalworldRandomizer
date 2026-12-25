# Tests of how the cases read a browser driver's measure of each key press: where the key went, in the browser's state
# at the press, on scripted observers and the simulated browsers. No live result counts on them.
import unittest
from collections.abc import Callable
from unittest import mock

from case_fakes.deliveries import deliveries
from case_fakes.profiles import CHROME_ON_WINDOWS, SAFARI_ON_MAC
from case_fakes.simulated_browser import START_STATE
from case_fakes.simulated_target import SimulatedTarget
from cases.browser import Browser
from cases.case_context import CaseContext
from cases.kept_chords import KEPT_CHORDS
from cases.key_delivery import KeyDelivery, delivery_of
from cases.key_observation import KeyObservation
from cases.key_observer import KeyObserver
from cases.key_press_record import KeyPressRecord
from cases.operating_system import OperatingSystem
from cases.shortcut import Chord
from cases.supplies import Supplies
from driver.key import Key
from driver.session import Session
from driver.step_failure import StepFailure

# The chord the scripted observations are of, which the simulated Chrome passes to the page, so that a second press
# still finds the page focused.
SELECT_FIRST = (Key.CONTROL, "1")

# The entry of KEPT_CHORDS for Chrome on Windows that lists SELECT_FIRST alone, for the tests of a kept key.
SELECT_FIRST_KEPT = {(Browser.CHROME, OperatingSystem.WINDOWS): frozenset({"Control+1"})}


# An observation of SELECT_FIRST with the facts given.
def observed(received: bool | None, handled: bool | None, focused: bool | None) -> KeyObservation:
    return KeyObservation(SELECT_FIRST, START_STATE, received, handled, focused, "scripted")


# A key observer that presses the given number of times and reports the observation it was given.
class ScriptedObserver(KeyObserver):
    # Reports the observation after the presses.
    def __init__(self, observation: KeyObservation, presses: int = 1) -> None:
        self._observation = observation
        self._presses = presses

    # KeyObserver: presses as scripted and reports the scripted observation.
    def observe(self, chord: Chord, press: Callable[[], None]) -> KeyObservation:
        for _ in range(self._presses):
            press()

        return self._observation


# Presses SELECT_FIRST through a case context on Chrome on Windows with the observer, with the headless tests given,
# after the three tabs of prepare_tabs when with_tabs is set, and returns the records of the key presses.
def press_select_first(observer: KeyObserver | None,
    headless_tests: tuple[str, ...] = ("Control and a digit select the tab at that place",),
    with_tabs: bool = False) -> tuple[KeyPressRecord, ...]:
    simulated = SimulatedTarget(CHROME_ON_WINDOWS)

    with Session("press", simulated.target, simulated.clock, simulated.output) as session:
        context = CaseContext(session, CHROME_ON_WINDOWS, Supplies(key_observer=observer))

        if with_tabs:
            context.prepare_tabs()

        context.press_chord(SELECT_FIRST, headless_tests)

    return context.key_presses


# delivery_of and CaseContext.press_chord in a browser.
class KeyDeliveryTests(unittest.TestCase):
    # The page's reception, the browser's handling and the focus decide the delivery.
    def test_the_facts_decide_the_delivery(self) -> None:
        expected = {
            (True, False, True): KeyDelivery.DELIVERED,
            (True, True, True): KeyDelivery.DELIVERED_AND_HANDLED,
            (False, True, True): KeyDelivery.KEPT,
            (False, True, False): KeyDelivery.KEPT,
            (True, True, False): KeyDelivery.FOCUS_TAKEN,
            (True, False, False): KeyDelivery.FOCUS_LOST,
            (False, False, False): KeyDelivery.FOCUS_LOST,
            (False, False, True): KeyDelivery.UNKNOWN,
            (None, True, True): KeyDelivery.UNKNOWN,
            (False, None, True): KeyDelivery.UNKNOWN,
            (False, True, None): KeyDelivery.UNKNOWN,
        }

        for facts, delivery in expected.items():
            with self.subTest(facts=facts):
                self.assertEqual(delivery, delivery_of(SELECT_FIRST, observed(*facts), 1))

    # A fault: the observation contradicts the press. Another chord, no browser state and other than one press each
    # make a bad observation, whatever the facts say.
    def test_an_observation_that_contradicts_the_press_is_bad(self) -> None:
        other_chord = KeyObservation((Key.CONTROL, "w"), START_STATE, False, True, True, "scripted")
        no_state = KeyObservation(SELECT_FIRST, " ", False, True, True, "scripted")

        self.assertEqual(KeyDelivery.BAD_OBSERVATION, delivery_of(SELECT_FIRST, other_chord, 1))
        self.assertEqual(KeyDelivery.BAD_OBSERVATION, delivery_of(SELECT_FIRST, no_state, 1))
        self.assertEqual(KeyDelivery.BAD_OBSERVATION, delivery_of(SELECT_FIRST, observed(False, True, True), 0))
        self.assertEqual(KeyDelivery.BAD_OBSERVATION, delivery_of(SELECT_FIRST, observed(False, True, True), 2))

    # A fault: the browser driver supplies no key observer. The press fails its step.
    def test_a_missing_observer_fails_the_press(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            press_select_first(None)

        self.assertEqual("press Control+1: expected a measure of where the key went from the driver; last observed "
            "the driver supplies none", str(raised.exception))

    # A fault: the observer cannot tell whether the page received the key. The press fails rather than counting as
    # kept by the browser.
    def test_an_ambiguous_observation_fails_the_press(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            press_select_first(ScriptedObserver(observed(None, True, True)))

        self.assertEqual("press Control+1: expected the key delivered to the page in Chrome 159.0 on Windows, as "
            f"KEPT_CHORDS says; last observed unknown with {START_STATE}: scripted", str(raised.exception))

    # A fault: the key reached neither the page nor the browser. The press fails as unknown.
    def test_a_key_that_went_nowhere_fails_the_press(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            press_select_first(ScriptedObserver(observed(False, False, True)))

        self.assertIn("last observed unknown with", str(raised.exception))

    # A fault: the page lost the focus while the browser did not keep the key. The press fails as a lost focus, not
    # as kept by the browser.
    def test_a_lost_focus_fails_the_press(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            press_select_first(ScriptedObserver(observed(True, False, False)))

        self.assertIn("last observed the page lost the focus with", str(raised.exception))

    # A fault: the browser took the focus over a key that must reach the page alone. The press fails.
    def test_a_taken_focus_fails_the_press(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            press_select_first(ScriptedObserver(observed(True, True, False)))

        self.assertIn("last observed delivered to the page, and the browser took the focus with", str(raised.exception))

    # A fault: an observer that never presses, or presses twice, or reports another chord. Each fails the press as a
    # bad observation.
    def test_a_bad_observer_fails_the_press(self) -> None:
        bad = {
            "pressed 0 times": ScriptedObserver(observed(False, True, True), presses=0),
            "pressed 2 times": ScriptedObserver(observed(False, True, True), presses=2),
            "watched Control+W": ScriptedObserver(
                KeyObservation((Key.CONTROL, "w"), START_STATE, False, True, True, "")),
        }

        for detail, observer in bad.items():
            with self.subTest(detail):
                with self.assertRaises(StepFailure) as raised:
                    press_select_first(observer)

                self.assertIn("last observed a bad observation with", str(raised.exception))
                self.assertIn(detail, str(raised.exception))

    # The record of a key that the browser kept says so, so that the case requires no app reaction to it, and names the
    # browser's state and the headless tests.
    @mock.patch.dict(KEPT_CHORDS, SELECT_FIRST_KEPT)
    def test_a_kept_key_is_recorded_with_its_headless_tests(self) -> None:
        press, = press_select_first(ScriptedObserver(observed(False, True, False)))

        self.assertTrue(press.kept)
        self.assertEqual(f"Control+1 kept by the browser with {START_STATE}: scripted; the headless tests "
            "Control and a digit select the tab at that place cover the app's reaction", press.text)

    # A fault: the observer reports a key kept while the page kept the focus, but the app received it and selected
    # tab 1. The strip must hold unchanged after a kept key, so the press fails.
    @mock.patch.dict(KEPT_CHORDS, SELECT_FIRST_KEPT)
    def test_a_kept_key_that_changed_the_app_fails_the_press(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            press_select_first(ScriptedObserver(observed(False, True, True)), with_tabs=True)

        self.assertIn("press Control+1: expected tab, tab, tab*, plus; search box 'three' caret 5 unchanged",
            str(raised.exception))

    # A fault: the browser kept a key that no headless test covers. The press fails rather than passing untested.
    @mock.patch.dict(KEPT_CHORDS, SELECT_FIRST_KEPT)
    def test_a_kept_key_without_a_headless_test_fails(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            press_select_first(ScriptedObserver(observed(False, True, True)), headless_tests=())

        self.assertIn("press Control+1: expected a headless test of the app's reaction to the key; last observed none",
            str(raised.exception))

    # Chrome keeps the restore key once it has a closed tab of its own, as the launcher starts it. A fault: Chrome has
    # none, so that the key reaches the page. The browser's state, not the chord, decides, and the press fails.
    def test_the_browser_state_at_the_press_decides_the_delivery(self) -> None:
        name = "Control+Shift+T brings back the tab closed last"

        with self.assertRaisesRegex(StepFailure, "last observed delivered to the page with 2 browser tabs, 0 closed"):
            SimulatedTarget(CHROME_ON_WINDOWS, closed_browser_tabs=0).run_case(name)

        press, = SimulatedTarget(CHROME_ON_WINDOWS).run_case(name)

        self.assertTrue(press.kept)
        self.assertIn("Control+Shift+T kept by the browser with 2 browser tabs, 1 closed", press.text)
        self.assertIn("Control keys add, close and bring back tabs", press.text)

    # Safari keeps Command+1 to 9 and passes Command+Shift+T on, as its probes read; each key is judged by its own
    # measure.
    def test_safari_keeps_the_digits_and_passes_the_restore_key(self) -> None:
        simulated = SimulatedTarget(SAFARI_ON_MAC)

        digits = simulated.run_case("Control+1 to Control+3 do nothing, then Command+1 to Command+3 select their tabs")
        self.assertEqual([("Control+2", KeyDelivery.DELIVERED_AND_HANDLED), ("Command+2", KeyDelivery.KEPT),
            ("Control+3", KeyDelivery.DELIVERED_AND_HANDLED), ("Command+3", KeyDelivery.KEPT),
            ("Control+1", KeyDelivery.DELIVERED_AND_HANDLED), ("Command+1", KeyDelivery.KEPT)], deliveries(digits))
        self.assertEqual([(f"Command+{number}", KeyDelivery.KEPT) for number in range(4, 10)],
            deliveries(simulated.run_case("Command+4 to Command+9 do nothing with 3 tabs")))
        self.assertEqual(KeyDelivery.DELIVERED, simulated.run_case(
            "Control+Shift+T does nothing, then Command+Shift+T brings back the tab closed last")[-1].delivery)

    # The app leaves Alt+Left and Alt+Right to the browser while no page has a history. Each press is recorded as
    # handled by both.
    def test_a_key_the_app_leaves_to_the_browser_is_recorded_as_handled_by_both(self) -> None:
        presses = SimulatedTarget(CHROME_ON_WINDOWS).run_case(
            "Alt+Left and Alt+Right do nothing while no page has a history")

        self.assertEqual([("Alt+Left", KeyDelivery.DELIVERED_AND_HANDLED),
            ("Alt+Right", KeyDelivery.DELIVERED_AND_HANDLED)], deliveries(presses))
        self.assertIn("Alt+Left delivered to the page and handled by the browser as well", presses[0].text)
