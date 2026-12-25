# Tests that a key the browser kept never leaves another key of the same case unpressed or unjudged: the Mac's
# Command keys after their Control keys and the second word move after the first, on the simulated browsers with chords
# kept as the tests choose. No live result counts on them.
import unittest
from unittest import mock

from case_fakes.browser_reaction import BrowserReaction
from case_fakes.deliveries import deliveries
from case_fakes.fault import Fault
from case_fakes.key_press import KeyPress
from case_fakes.profiles import CHROME_ON_WINDOWS, SAFARI_ON_MAC
from case_fakes.simulated_target import SimulatedTarget
from cases.browser import Browser
from cases.catalog import cases_for
from cases.kept_chords import KEPT_CHORDS
from cases.key_delivery import KeyDelivery
from cases.operating_system import OperatingSystem
from driver.key import Key
from driver.step_failure import StepFailure

# The case of the Mac's Control+Shift+T beside Command+Shift+T, which Safari passes to the page.
RESTORE_PAIR = "Control+Shift+T does nothing, then Command+Shift+T brings back the tab closed last"

# The case of the Mac's Control+T beside Command+T.
NEW_TAB_PAIR = "Control+T does nothing, then Command+T adds a selected tab"

# The case of the Mac's word moves.
WORD_MOVES = "Alt+Left and Alt+Right move the caret by a word"

# Control+Shift+T as the simulated browser reads it.
CONTROL_SHIFT_T: KeyPress = (frozenset({Key.CONTROL, Key.SHIFT}), "t")

# Control+T as the simulated browser reads it.
CONTROL_T: KeyPress = (frozenset({Key.CONTROL}), "t")

# Option+Left as the simulated browser reads it.
OPTION_LEFT: KeyPress = (frozenset({Key.ALT}), Key.LEFT)


# Safari with the app's faults planted, reacting to the chord as given.
def safari_reacting(key: KeyPress, reaction: BrowserReaction,
    faults: frozenset[Fault] = frozenset()) -> SimulatedTarget:
    return SimulatedTarget(SAFARI_ON_MAC, faults, {key: reaction})


# Cases with more than one key in a browser that kept one of them.
class KeyPairTests(unittest.TestCase):
    # Lists the chords that the tests make Safari keep among those it is expected to keep.
    def setUp(self) -> None:
        safari = (Browser.SAFARI, OperatingSystem.MACOS)
        kept = KEPT_CHORDS[safari] | {"Control+Shift+T", "Control+T", "Alt+Left"}
        patch = mock.patch.dict(KEPT_CHORDS, {safari: kept})
        patch.start()
        self.addCleanup(patch.stop)

    # The browser keeps Control+Shift+T. Command+Shift+T is still pressed, reaches the app and brings the tab back.
    def test_a_kept_control_key_leaves_its_command_key_pressed_and_judged(self) -> None:
        presses = safari_reacting(CONTROL_SHIFT_T, BrowserReaction.KEEP).run_case(RESTORE_PAIR)

        self.assertEqual([("Control+Shift+T", KeyDelivery.KEPT), ("Command+Shift+T", KeyDelivery.DELIVERED)],
            deliveries(presses))
        self.assertIn("the Control keys of the other systems do nothing on a Mac", presses[0].text)

    # A fault: the app ignores every shortcut while the browser keeps Control+Shift+T. The Command key's missing
    # reaction fails the case, so a kept Control key never hides it.
    def test_a_command_key_that_does_nothing_fails_after_a_kept_control_key(self) -> None:
        simulated = safari_reacting(CONTROL_SHIFT_T, BrowserReaction.KEEP, frozenset({Fault.SHORTCUTS_DO_NOTHING}))

        with self.assertRaises(StepFailure) as raised:
            simulated.run_case(RESTORE_PAIR)

        self.assertIn("press Command+Shift+T: expected tab 2 back in its place within", str(raised.exception))

    # A fault: the browser keeps Control+T and takes the focus from the page with a tab of its own. Command+T cannot
    # be pressed in the page, and the case fails rather than passing on the kept Control key.
    def test_a_kept_key_that_took_the_focus_fails_the_next_key(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            safari_reacting(CONTROL_T, BrowserReaction.OPEN_TAB).run_case(NEW_TAB_PAIR)

        self.assertEqual("press Command+T: expected the page focused for the key; last observed the page lost the "
            "focus when the browser kept Control+T", str(raised.exception))

    # The browser keeps Option+Left. Option+Right is still pressed from inside the first word and judged.
    def test_a_kept_word_move_leaves_the_other_pressed_and_judged(self) -> None:
        presses = safari_reacting(OPTION_LEFT, BrowserReaction.KEEP).run_case(WORD_MOVES)

        self.assertEqual([("Alt+Left", KeyDelivery.KEPT), ("Alt+Right", KeyDelivery.DELIVERED_AND_HANDLED)],
            deliveries(presses))

    # A fault: the app moves the caret by one character while the browser keeps Option+Left. Option+Right's wrong
    # move fails the case.
    def test_a_wrong_word_move_fails_after_the_other_was_kept(self) -> None:
        simulated = safari_reacting(OPTION_LEFT, BrowserReaction.KEEP, frozenset({Fault.WORD_MOVES_BY_ONE_CHARACTER}))

        with self.assertRaises(StepFailure) as raised:
            simulated.run_case(WORD_MOVES)

        self.assertIn("press Alt+Right: expected the search box with the keys, holding 'alpha betax' with the caret at "
            "5 within", str(raised.exception))

    # A cycling key that the browser keeps has one case, which presses it once and records the press.
    def test_a_kept_cycling_key_has_one_case_that_presses_it_once(self) -> None:
        name, = [case.name for case in cases_for(CHROME_ON_WINDOWS) if case.name.startswith("Control+Tab ")]

        self.assertEqual([("Control+Tab", KeyDelivery.KEPT)],
            deliveries(SimulatedTarget(CHROME_ON_WINDOWS).run_case(name)))
