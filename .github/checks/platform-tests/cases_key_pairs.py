# Tests that a key the browser kept never leaves another key of the same case unpressed or unjudged: the Mac's
# Command keys after their Control keys, the second word move after the first and a second press of the tab cycling
# keys, on the simulated browsers with chords kept as the tests choose. No live result counts on them.
import unittest
from unittest import mock

from case_fakes.fault import Fault
from case_fakes.profiles import CHROME_ON_WINDOWS, FIREFOX_ON_MAC, PROFILES
from case_fakes.simulated_browser import BrowserKey, BrowserReaction
from case_fakes.simulated_target import SimulatedTarget
from cases.browser import Browser
from cases.kept_chords import KEPT_CHORDS
from cases.key_delivery import KeyDelivery
from cases.key_press_record import KeyPressRecord
from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction
from cases.shortcut_cases import cycling_case
from cases.shortcuts import shortcut_for
from driver.key import Key
from driver.step_failure import StepFailure

# The case of the Mac's Control+Shift+T beside Command+Shift+T, which Firefox passes to the page.
RESTORE_PAIR = "Control+Shift+T does nothing, then Command+Shift+T brings back the tab closed last"

# The case of the Mac's Control+T beside Command+T.
NEW_TAB_PAIR = "Control+T does nothing, then Command+T adds a selected tab"

# The case of the Mac's word moves.
WORD_MOVES = "Alt+Left and Alt+Right move the caret by a word"

# Control+Shift+T as the simulated browser reads it.
CONTROL_SHIFT_T: BrowserKey = (frozenset({Key.CONTROL, Key.SHIFT}), "t")

# Control+T as the simulated browser reads it.
CONTROL_T: BrowserKey = (frozenset({Key.CONTROL}), "t")

# Option+Left as the simulated browser reads it.
OPTION_LEFT: BrowserKey = (frozenset({Key.ALT}), Key.LEFT)


# Firefox on the Mac with the app's faults planted, reacting to the chord as given.
def firefox_reacting(key: BrowserKey, reaction: BrowserReaction,
    faults: frozenset[Fault] = frozenset()) -> SimulatedTarget:
    simulated = SimulatedTarget(FIREFOX_ON_MAC, faults)
    assert simulated.browser is not None
    simulated.browser.react(key, reaction)
    return simulated


# The chord and delivery of each press.
def deliveries(presses: list[KeyPressRecord]) -> list[tuple[str, KeyDelivery]]:
    return [(press.chord, press.delivery) for press in presses]


# Cases with more than one key in a browser that kept one of them.
class KeyPairTests(unittest.TestCase):
    # Lists the chords that the tests make Firefox on the Mac keep among those it is expected to keep.
    def setUp(self) -> None:
        firefox = (Browser.FIREFOX, OperatingSystem.MACOS)
        kept = KEPT_CHORDS[firefox] | {"Control+Shift+T", "Control+T", "Alt+Left"}
        patch = mock.patch.dict(KEPT_CHORDS, {firefox: kept})
        patch.start()
        self.addCleanup(patch.stop)

    # The browser keeps Control+Shift+T. Command+Shift+T is still pressed, reaches the app and brings the tab back.
    def test_a_kept_control_key_leaves_its_command_key_pressed_and_judged(self) -> None:
        presses = firefox_reacting(CONTROL_SHIFT_T, BrowserReaction.KEEP).run_case(RESTORE_PAIR)

        self.assertEqual([("Control+Shift+T", KeyDelivery.INTERCEPTED), ("Command+Shift+T", KeyDelivery.DELIVERED)],
            deliveries(presses))
        self.assertIn("the Control keys of the other systems do nothing on a Mac", presses[0].text)

    # A fault: the app ignores every shortcut while the browser keeps Control+Shift+T. The Command key's missing
    # reaction fails the case, so a kept Control key never hides it.
    def test_a_command_key_that_does_nothing_fails_after_a_kept_control_key(self) -> None:
        simulated = firefox_reacting(CONTROL_SHIFT_T, BrowserReaction.KEEP, frozenset({Fault.SHORTCUTS_DO_NOTHING}))

        with self.assertRaises(StepFailure) as raised:
            simulated.run_case(RESTORE_PAIR)

        self.assertIn("press Command+Shift+T: expected tab 2 back in its place within", str(raised.exception))

    # A fault: the browser keeps Control+T and takes the focus from the page with a tab of its own. Command+T cannot
    # be pressed in the page, and the case fails rather than passing on the kept Control key.
    def test_a_kept_key_that_took_the_focus_fails_the_next_key(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            firefox_reacting(CONTROL_T, BrowserReaction.OPEN_TAB).run_case(NEW_TAB_PAIR)

        self.assertEqual("press Command+T: expected the page focused for the key; last observed the page lost the "
            "focus when the browser kept Control+T", str(raised.exception))

    # The browser keeps Option+Left. Option+Right is still pressed from inside the first word and judged.
    def test_a_kept_word_move_leaves_the_other_pressed_and_judged(self) -> None:
        presses = firefox_reacting(OPTION_LEFT, BrowserReaction.KEEP).run_case(WORD_MOVES)

        self.assertEqual([("Alt+Left", KeyDelivery.INTERCEPTED), ("Alt+Right", KeyDelivery.DELIVERED_AND_HANDLED)],
            deliveries(presses))

    # A fault: the app moves the caret by one character while the browser keeps Option+Left. Option+Right's wrong
    # move fails the case.
    def test_a_wrong_word_move_fails_after_the_other_was_kept(self) -> None:
        simulated = firefox_reacting(OPTION_LEFT, BrowserReaction.KEEP, frozenset({Fault.WORD_MOVES_BY_ONE_CHARACTER}))

        with self.assertRaises(StepFailure) as raised:
            simulated.run_case(WORD_MOVES)

        self.assertIn("press Alt+Right: expected 'alpha betax' with the caret at 5 within", str(raised.exception))

    # Every browser keeps Control+Tab and shows its other tab. A fault: a case presses the key a second time in the same
    # browser. The second press cannot reach the page and fails, so each case of the key presses it once.
    def test_a_second_press_of_a_kept_cycling_key_in_one_browser_fails(self) -> None:
        for profile in PROFILES:
            if profile.is_desktop:
                continue

            with self.subTest(profile.name):
                system = profile.operating_system
                case = cycling_case(shortcut_for(system, ShortcutAction.NEXT_TAB),
                    shortcut_for(system, ShortcutAction.PREVIOUS_TAB))

                with self.assertRaises(StepFailure) as raised:
                    SimulatedTarget(profile).run(case)

                self.assertEqual("press Control+Tab: expected the page focused for the key; last observed the page "
                    "lost the focus when the browser kept Control+Tab", str(raised.exception))

    # Each case of a kept cycling key makes its press in a browser of its own, and the press is recorded.
    def test_each_case_of_a_kept_cycling_key_presses_it_once(self) -> None:
        simulated = SimulatedTarget(CHROME_ON_WINDOWS)

        for name in ("Control+Tab selects the next tab", "Control+Tab on the last tab selects the first"):
            with self.subTest(name):
                self.assertEqual([("Control+Tab", KeyDelivery.INTERCEPTED)], deliveries(simulated.run_case(name)))
