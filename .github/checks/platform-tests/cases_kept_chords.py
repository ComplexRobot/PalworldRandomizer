# Tests of KEPT_CHORDS, the chords that each browser is expected to keep for itself: a press that goes elsewhere fails
# its case, in both directions. They run on the simulated browsers, and no live result counts on them.
import unittest

from case_fakes.profiles import CHROME_ON_WINDOWS, FIREFOX_ON_LINUX, PROFILES, SAFARI_ON_MAC, WINDOWS_DESKTOP
from case_fakes.simulated_browser import BrowserKey, BrowserReaction
from case_fakes.simulated_target import SimulatedTarget
from cases.browser import Browser
from cases.kept_chords import KEPT_CHORDS, kept_chords
from cases.operating_system import OperatingSystem
from cases.shortcuts import inert_shortcuts, shortcuts
from cases.target_profile import TargetProfile
from driver.key import Key
from driver.step_failure import StepFailure


# KEPT_CHORDS and the cases that press its chords.
class KeptChordsTests(unittest.TestCase):
    # The message with which the case fails on the target while the browser reacts to the key as given.
    def failure(self, profile: TargetProfile, case_name: str, key: BrowserKey, reaction: BrowserReaction) -> str:
        simulated = SimulatedTarget(profile)
        assert simulated.browser is not None
        simulated.browser.react(key, reaction)

        with self.assertRaises(StepFailure) as raised:
            simulated.run_case(case_name)

        return str(raised.exception)

    # A fault: the browser newly keeps a key that must reach the page. The case fails although a headless test covers
    # the key, and names the browser, its version, the system, the key and what was expected and seen.
    def test_a_key_that_the_browser_newly_keeps_fails_its_case(self) -> None:
        self.assertEqual("press Control+1: expected the key delivered to the page in Chrome 159.0 on Windows, as "
            "KEPT_CHORDS says; last observed kept by the browser with 2 browser tabs, 1 closed: keydown not seen in "
            "the page, browser handled the key", self.failure(CHROME_ON_WINDOWS, "Control+1 selects tab 1",
                (frozenset({Key.CONTROL}), "1"), BrowserReaction.KEEP))

    # A fault: a key that the browser keeps starts to reach the page. The case fails although the app reacts to it.
    def test_a_kept_key_that_starts_to_reach_the_page_fails_its_case(self) -> None:
        self.assertEqual("press Control+T: expected the key kept by the browser in Firefox 162.0 on Linux, as "
            "KEPT_CHORDS says; last observed delivered to the page with 2 browser tabs, 1 closed: keydown seen in the "
            "page, browser left the key",
            self.failure(FIREFOX_ON_LINUX, "Control+T adds a selected tab", (frozenset({Key.CONTROL}), "t"),
                BrowserReaction.SWITCH_TAB_UNLESS_CANCELED))

    # A fault: the runner meets a difference. It fails the case and goes on with the others.
    def test_the_runner_fails_only_the_case_of_the_changed_key(self) -> None:
        simulated = SimulatedTarget(SAFARI_ON_MAC)
        assert simulated.browser is not None
        simulated.browser.react((frozenset({Key.COMMAND}), "["), BrowserReaction.KEEP)

        self.assertEqual(1, simulated.runner().run())

        failed = [line for line in simulated.output.getvalue().splitlines() if line.startswith("FAIL ")]
        self.assertEqual(1, len(failed))
        self.assertIn("FAIL Command+[ does nothing while no page has a history: press Command+[: expected the key "
            "delivered to the page in Safari 27.2 on macOS", failed[0])

    # Every browser target has an entry, and every entry a target.
    def test_every_browser_target_has_an_entry(self) -> None:
        self.assertEqual(set(KEPT_CHORDS),
            {(profile.browser, profile.operating_system) for profile in PROFILES if profile.browser is not None})

    # Every chord listed is one that the cases press on the system, so that no misspelled chord stands in the list.
    def test_every_listed_chord_is_pressed_by_the_cases(self) -> None:
        for browser, system in KEPT_CHORDS:
            with self.subTest(browser=browser, system=system):
                pressed = {chord.text for chord in shortcuts(system) + inert_shortcuts(system)}
                self.assertEqual(set(), KEPT_CHORDS[browser, system] - pressed)

    # A fault: a browser target without its version, and a version without a browser. Neither profile can be made.
    def test_a_browser_and_its_version_go_together(self) -> None:
        for browser, version in ((Browser.CHROME, None), (Browser.CHROME, ""), (None, "159.0")):
            with self.subTest(browser=browser, version=version):
                with self.assertRaisesRegex(ValueError, "Chrome on Linux needs a browser version exactly when"):
                    TargetProfile("Chrome on Linux", OperatingSystem.LINUX, browser, version)

    # The list is looked up by the browser and the system: Chrome keeps the restore key and Firefox does not. The
    # desktop app keeps no key.
    def test_the_entry_is_the_one_of_the_target(self) -> None:
        self.assertIn("Control+Shift+T", kept_chords(CHROME_ON_WINDOWS))
        self.assertNotIn("Control+Shift+T", kept_chords(FIREFOX_ON_LINUX))
        self.assertEqual(frozenset(), kept_chords(WINDOWS_DESKTOP))
