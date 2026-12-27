# Tests of which cases apply to each target, and of their names.
import unittest
from unittest import mock

from case_fakes.profiles import (CHROME_ON_LINUX, CHROME_ON_WINDOWS, FIREFOX_ON_LINUX, MAC_DESKTOP, PROFILES,
    SAFARI_ON_MAC, WINDOWS_DESKTOP)
from cases.browser import Browser
from cases.catalog import cases_for
from cases.operating_system import OperatingSystem
from cases.target_profile import TargetProfile


# The names of the target's cases.
def names(profile: TargetProfile) -> list[str]:
    return [case.name for case in cases_for(profile)]


# The cases of each target.
class CatalogTests(unittest.TestCase):
    # Each target gets the cases of the tabs, the pages, the search box, the drops, the language list and the panels and
    # those of its shortcuts, and Firefox that of its layout.
    def test_each_target_gets_the_cases_of_its_system_and_browser(self) -> None:
        self.assertEqual(19, len(names(CHROME_ON_WINDOWS)))
        self.assertEqual(20, len(names(CHROME_ON_LINUX)))
        self.assertEqual(20, len(names(FIREFOX_ON_LINUX)))
        self.assertEqual(22, len(names(SAFARI_ON_MAC)))

    # Only Linux pastes on a middle click, and Firefox only on one into a text box. Only Firefox gets the case of the
    # wrapped tabs, since the web views of the desktop app are those of the other browsers.
    def test_the_cases_of_one_system_or_browser_stay_there(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile.name):
                pastes = profile.operating_system == OperatingSystem.LINUX and profile.browser != Browser.FIREFOX
                self.assertEqual(pastes, "A middle click on the selected tab pastes nothing" in names(profile))
                self.assertEqual(profile.browser == Browser.FIREFOX,
                    "Wrapped tabs leave the language and the settings button at the end of the first row"
                    in names(profile))

    # A browser gets the key cases of its system, also for a key that it keeps, since where each press goes is measured
    # as it runs. The Mac's inert Control keys are judged beside their Command keys, which get no second case of their
    # own.
    def test_the_shortcut_cases_follow_the_system_alone(self) -> None:
        windows_cases = ["Control+T adds a selected tab", "Control+W closes the selected tab into an Undo item",
            "Control+Shift+T brings back the tab closed last", "Control+Tab selects the next tab",
            "Control+Shift+Tab selects the previous tab", "Control+1 to Control+3 select their tabs",
            "Control+4 to Control+9 do nothing with 3 tabs",
            "Alt+Left and Alt+Right do nothing while no page has a history"]
        mac_cases = ["Alt+Left and Alt+Right move the caret by a word",
            "Control+T does nothing, then Command+T adds a selected tab",
            "Control+W does nothing, then Command+W closes the selected tab into an Undo item",
            "Control+Shift+T does nothing, then Command+Shift+T brings back the tab closed last",
            "Control+Tab selects the next tab", "Control+Shift+Tab selects the previous tab",
            "Shift+Command+] selects the next tab", "Shift+Command+[ selects the previous tab",
            "Control+1 to Control+3 do nothing, then Command+1 to Command+3 select their tabs",
            "Command+4 to Command+9 do nothing with 3 tabs",
            "Command+[ and Command+] do nothing while no page has a history"]

        for profile, expected in ((WINDOWS_DESKTOP, windows_cases), (CHROME_ON_WINDOWS, windows_cases),
            (FIREFOX_ON_LINUX, windows_cases), (MAC_DESKTOP, mac_cases), (SAFARI_ON_MAC, mac_cases)):
            with self.subTest(profile.name):
                self.assertEqual(expected, [name for name in names(profile) if "+" in name])

    # Every name is used once on each target.
    def test_every_name_is_used_once(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile.name):
                self.assertEqual(len(names(profile)), len(set(names(profile))))

    # A fault: two cases share a name. The catalog refuses them.
    def test_two_cases_with_one_name_are_refused(self) -> None:
        tab_cases = cases_for(WINDOWS_DESKTOP)[:1]

        with mock.patch("cases.catalog.DROP_CASES", tab_cases):
            with self.assertRaises(ValueError) as raised:
                cases_for(WINDOWS_DESKTOP)

        self.assertIn("The plus adds one selected tab", str(raised.exception))
