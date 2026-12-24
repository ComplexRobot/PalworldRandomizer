# Tests of which cases apply to each target, and of their names.
import unittest
from unittest import mock

from case_fakes.profiles import (CHROME_ON_WINDOWS, FIREFOX_ON_LINUX, FIREFOX_ON_MAC, MAC_DESKTOP, PROFILES,
    WINDOWS_DESKTOP)
from cases.browser import Browser
from cases.catalog import cases_for
from cases.operating_system import OperatingSystem
from cases.tab_cases import TAB_CASES
from cases.target_profile import TargetProfile


# The names of the target's cases.
def names(profile: TargetProfile) -> list[str]:
    return [case.name for case in cases_for(profile)]


# The cases of each target.
class CatalogTests(unittest.TestCase):
    # Each target gets the cases of the tabs, the search box, the drops and the language list, its shortcuts and the
    # window cases of its build.
    def test_each_target_gets_the_cases_of_its_system_and_build(self) -> None:
        self.assertEqual(26, len(names(WINDOWS_DESKTOP)))
        self.assertEqual(32, len(names(MAC_DESKTOP)))
        self.assertEqual(23, len(names(CHROME_ON_WINDOWS)))
        self.assertEqual(25, len(names(FIREFOX_ON_LINUX)))
        self.assertEqual(27, len(names(FIREFOX_ON_MAC)))

    # The desktop app gets the case of its window buttons, and a browser the check that the page draws none.
    def test_window_controls_stay_out_of_the_browsers(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile.name):
                self.assertEqual(profile.is_desktop, "The strip leaves the window buttons clear" in names(profile))
                self.assertEqual(not profile.is_desktop, "A browser page shows no window buttons" in names(profile))

    # Only Linux pastes on a middle click, and only Firefox gets the case of the wrapped tabs, since the web views of
    # the desktop app are those of the other browsers.
    def test_the_cases_of_one_system_or_browser_stay_there(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile.name):
                self.assertEqual(profile.operating_system == OperatingSystem.LINUX,
                    "A middle click on the selected tab pastes nothing" in names(profile))
                self.assertEqual(profile.browser == Browser.FIREFOX,
                    "Wrapped tabs leave the language and the settings button at the end of the first row"
                    in names(profile))

    # A browser gets every key case of its system but the second one of a key that it keeps and those of the next and
    # previous tab keys in turn, since where each press goes is measured as it runs. The Mac's inert Control keys are
    # judged beside their Command keys, which get no second case of their own. The two keys that the app leaves to
    # Firefox on the Mac have a case each that says so.
    def test_the_shortcut_cases_follow_the_system_alone(self) -> None:
        self.assertIn("Control+T adds a selected tab", names(WINDOWS_DESKTOP))
        self.assertIn("Control+T adds a selected tab", names(CHROME_ON_WINDOWS))
        self.assertIn("Control+4 to Control+9 do nothing with 3 tabs", names(CHROME_ON_WINDOWS))
        self.assertIn("Control+T does nothing, then Command+T adds a selected tab", names(MAC_DESKTOP))
        self.assertIn("Control+Shift+T does nothing, then Command+Shift+T brings back the tab closed last",
            names(FIREFOX_ON_MAC))
        self.assertIn("Control+T does nothing, then Command+T adds a selected tab", names(FIREFOX_ON_MAC))
        self.assertNotIn("Command+T adds a selected tab", names(FIREFOX_ON_MAC))
        self.assertEqual(["Control+Tab on the last tab selects the first",
            "Control+Shift+Tab on the first tab selects the last",
            "Shift+Command+] selects the next tab", "Shift+Command+] on the last tab selects the first",
            "Shift+Command+[ selects the previous tab", "Shift+Command+[ on the first tab selects the last",
            "Control+Tab twice, then Control+Shift+Tab twice go from tab to tab",
            "Shift+Command+] twice, then Shift+Command+[ twice go from tab to tab"],
            [name for name in names(MAC_DESKTOP) if "+" in name and name not in names(FIREFOX_ON_MAC)])
        self.assertEqual(["Shift+Command+] leaves the app's tab alone", "Shift+Command+[ leaves the app's tab alone"],
            [name for name in names(FIREFOX_ON_MAC) if "+" in name and name not in names(MAC_DESKTOP)])
        self.assertIn("Alt+Left and Alt+Right move the caret by a word", names(MAC_DESKTOP))
        self.assertNotIn("Alt+Left and Alt+Right move the caret by a word", names(WINDOWS_DESKTOP))

    # Each next and previous tab key of the desktop app has a case that starts on the middle tab and one that starts at
    # an end.
    def test_each_cycling_key_has_a_case_inside_the_strip_and_one_at_its_end(self) -> None:
        for next_tab, previous_tab in (("Control+Tab", "Control+Shift+Tab"), ("Shift+Command+]", "Shift+Command+[")):
            with self.subTest(key=next_tab):
                self.assertLessEqual({f"{next_tab} selects the next tab",
                    f"{next_tab} on the last tab selects the first", f"{previous_tab} selects the previous tab",
                    f"{previous_tab} on the first tab selects the last"}, set(names(MAC_DESKTOP)))

    # Every name is used once on each target.
    def test_every_name_is_used_once(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile.name):
                self.assertEqual(len(names(profile)), len(set(names(profile))))

    # A fault: two cases share a name. The catalog refuses them.
    def test_two_cases_with_one_name_are_refused(self) -> None:
        with mock.patch("cases.catalog.TAB_CASES", TAB_CASES + TAB_CASES[:1]):
            with self.assertRaises(ValueError) as raised:
                cases_for(WINDOWS_DESKTOP)

        self.assertIn("The plus adds one selected tab", str(raised.exception))
