# Tests of how the cases read a browser driver's measure of each key press: where the key went, in the browser's state
# at the press, on scripted observers and the simulated browsers. No live result counts on them.
import unittest
from collections.abc import Callable
from unittest import mock

from case_fakes.profiles import CHROME_ON_WINDOWS, FIREFOX_ON_MAC, SAFARI_ON_MAC
from case_fakes.simulated_browser import BrowserReaction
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

# A browser state for the scripted observations.
STATE = "2 browser tabs, 1 closed"

# The entry of KEPT_CHORDS for Chrome on Windows that lists SELECT_FIRST alone, for the tests of a kept key.
SELECT_FIRST_KEPT = {(Browser.CHROME, OperatingSystem.WINDOWS): frozenset({"Control+1"})}


# An observation of SELECT_FIRST with the facts given.
def observed(received: bool | None, handled: bool | None, focused: bool | None) -> KeyObservation:
    return KeyObservation(SELECT_FIRST, STATE, received, handled, focused, "scripted")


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
# after the three tabs of prepare_tabs when with_tabs is set. Returns whether the app received the press, and the
# key presses recorded.
def press_select_first(observer: KeyObserver | None,
    headless_tests: tuple[str, ...] = ("Control and a digit select the tab at that place",),
    with_tabs: bool = False) -> tuple[bool, list[KeyPressRecord]]:
    simulated = SimulatedTarget(CHROME_ON_WINDOWS)

    with Session("press", simulated.target, simulated.clock, simulated.output) as session:
        context = CaseContext(session, CHROME_ON_WINDOWS, Supplies(key_observer=observer))

        if with_tabs:
            context.prepare_tabs()

        received = context.press_shortcut(SELECT_FIRST, headless_tests)

    return received, context.key_presses


# delivery_of and CaseContext.press_shortcut in a browser.
class KeyDeliveryTests(unittest.TestCase):
    # The page's reception, the browser's handling and the focus decide the delivery.
    def test_the_facts_decide_the_delivery(self) -> None:
        expected = {
            (True, False, True): KeyDelivery.DELIVERED,
            (True, True, True): KeyDelivery.DELIVERED_AND_HANDLED,
            (False, True, True): KeyDelivery.INTERCEPTED,
            (False, True, False): KeyDelivery.INTERCEPTED,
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
        other_chord = KeyObservation((Key.CONTROL, "w"), STATE, False, True, True, "scripted")
        no_state = KeyObservation(SELECT_FIRST, " ", False, True, True, "scripted")

        self.assertEqual(KeyDelivery.BAD_OBSERVATION, delivery_of(SELECT_FIRST, other_chord, 1))
        self.assertEqual(KeyDelivery.BAD_OBSERVATION, delivery_of(SELECT_FIRST, no_state, 1))
        self.assertEqual(KeyDelivery.BAD_OBSERVATION, delivery_of(SELECT_FIRST, observed(False, True, True), 0))
        self.assertEqual(KeyDelivery.BAD_OBSERVATION, delivery_of(SELECT_FIRST, observed(False, True, True), 2))

    # A fault: the browser driver supplies no key observer. The press fails its step.
    def test_a_missing_observer_fails_the_press(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            press_select_first(None)

        self.assertEqual("press Control+1: expected the browser driver's measure of where the key went; last observed "
            "no key observer", str(raised.exception))

    # A fault: the observer cannot tell whether the page received the key. The press fails rather than counting as
    # kept by the browser.
    def test_an_ambiguous_observation_fails_the_press(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            press_select_first(ScriptedObserver(observed(None, True, True)))

        self.assertEqual("press Control+1: expected the key delivered to the page in Chrome 159.0 on Windows, as "
            f"KEPT_CHORDS says; last observed unknown with {STATE}: scripted", str(raised.exception))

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
            "watched Control+W": ScriptedObserver(KeyObservation((Key.CONTROL, "w"), STATE, False, True, True, "")),
        }

        for detail, observer in bad.items():
            with self.subTest(detail):
                with self.assertRaises(StepFailure) as raised:
                    press_select_first(observer)

                self.assertIn("last observed a bad observation with", str(raised.exception))
                self.assertIn(detail, str(raised.exception))

    # A key the browser kept returns False, so that the case requires no app reaction to it, and its record names
    # the browser's state and the headless tests.
    @mock.patch.dict(KEPT_CHORDS, SELECT_FIRST_KEPT)
    def test_a_kept_key_is_recorded_with_its_headless_tests(self) -> None:
        received, presses = press_select_first(ScriptedObserver(observed(False, True, False)))

        self.assertFalse(received)
        self.assertEqual([f"Control+1 kept by the browser with {STATE}: scripted; the headless tests "
            "Control and a digit select the tab at that place cover the app's reaction"],
            [press.text for press in presses])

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
        with_closed_tab = SimulatedTarget(CHROME_ON_WINDOWS)
        without_closed_tab = SimulatedTarget(CHROME_ON_WINDOWS)
        assert without_closed_tab.browser is not None
        without_closed_tab.browser.closed_tabs_at_start = 0

        with self.assertRaisesRegex(StepFailure, "last observed delivered to the page with 2 browser tabs, 0 closed"):
            without_closed_tab.run_case(name)

        presses = with_closed_tab.run_case(name)

        self.assertEqual([KeyDelivery.INTERCEPTED], [press.delivery for press in presses])
        self.assertIn("Control+Shift+T kept by the browser with 2 browser tabs, 1 closed", presses[0].text)
        self.assertIn("Control keys add, close and bring back tabs", presses[0].text)

    # Safari keeps Command+1 to 9 and passes Command+Shift+T on, as its probes read; each key is judged by its own
    # measure.
    def test_safari_keeps_the_digits_and_passes_the_restore_key(self) -> None:
        simulated = SimulatedTarget(SAFARI_ON_MAC)

        self.assertIn("Command+1 kept by the browser", simulated.run_case(
            "Control+1 does nothing, then Command+1 selects tab 1")[-1].text)
        self.assertIn("Command+9 kept by the browser",
            simulated.run_case("Command+4 to Command+9 do nothing with 3 tabs")[-1].text)
        self.assertEqual(KeyDelivery.INTERCEPTED,
            simulated.run_case("Control+3 does nothing, then Command+3 selects tab 3")[-1].delivery)
        self.assertEqual(KeyDelivery.DELIVERED, simulated.run_case(
            "Control+Shift+T does nothing, then Command+Shift+T brings back the tab closed last")[-1].delivery)

    # Firefox on the Mac goes to another of its tabs on Shift+Command+], which it also passes to the page. The app
    # leaves the key to it. A fault: Firefox keeps the key from the page. The press fails.
    def test_a_key_left_to_firefox_must_reach_the_page_and_firefox(self) -> None:
        name = "Shift+Command+] leaves the app's tab alone"
        presses = SimulatedTarget(FIREFOX_ON_MAC).run_case(name)

        self.assertEqual([KeyDelivery.FOCUS_TAKEN], [press.delivery for press in presses])

        keeping = SimulatedTarget(FIREFOX_ON_MAC)
        assert keeping.browser is not None
        keeping.browser.react((frozenset({Key.SHIFT, Key.COMMAND}), "]"), BrowserReaction.KEEP)

        with self.assertRaisesRegex(StepFailure, "the browser took the focus in Firefox 162.0 on macOS, as LEFT_CHORDS "
            "says; last observed kept by the browser"):
            keeping.run_case(name)

    # The app leaves Alt+Left to the browser while no page has a history. The press is recorded as handled by both.
    def test_a_key_the_app_leaves_to_the_browser_is_recorded_as_handled_by_both(self) -> None:
        presses = SimulatedTarget(CHROME_ON_WINDOWS).run_case("Alt+Left does nothing while no page has a history")

        self.assertEqual([KeyDelivery.DELIVERED_AND_HANDLED], [press.delivery for press in presses])
        self.assertIn("Alt+Left delivered to the page and handled by the browser as well", presses[0].text)
