# Tests of which cases apply to each target, and of their names.
import unittest
from unittest import mock

from case_fakes.profiles import CHROME_ON_WINDOWS, FIREFOX_ON_MAC, LINUX_DESKTOP, MAC_DESKTOP, PROFILES, WINDOWS_DESKTOP
from cases.catalog import cases_for
from cases.tab_cases import TAB_CASES
from cases.target_profile import TargetProfile


# The names of the target's cases.
def names(profile: TargetProfile) -> list[str]:
    return [case.name for case in cases_for(profile)]


# The cases of each target.
class CatalogTests(unittest.TestCase):
    # Each target gets the tab cases, the search box, its shortcuts and the window cases of its build.
    def test_each_target_gets_the_cases_of_its_system_and_build(self) -> None:
        self.assertEqual(34, len(names(WINDOWS_DESKTOP)))
        self.assertEqual(46, len(names(MAC_DESKTOP)))
        self.assertEqual(27, len(names(CHROME_ON_WINDOWS)))
        self.assertEqual(38, len(names(FIREFOX_ON_MAC)))

    # The desktop app gets the window's cases, and a browser only the check that the page draws no window button.
    def test_window_controls_stay_out_of_the_browsers(self) -> None:
        self.assertIn("The window buttons maximize, restore and minimize", names(WINDOWS_DESKTOP))
        self.assertIn("A double-click on empty strip space maximizes and restores", names(MAC_DESKTOP))
        self.assertIn("The Close button ends the app with no error", names(LINUX_DESKTOP))
        self.assertNotIn("The Close button ends the app with no error", names(FIREFOX_ON_MAC))
        self.assertNotIn("A browser page shows no window buttons", names(WINDOWS_DESKTOP))
        self.assertIn("A browser page shows no window buttons", names(CHROME_ON_WINDOWS))
        self.assertNotIn("Dragging the strip moves the window", names(CHROME_ON_WINDOWS))

    # A browser gets every key case of its system but those of the next and previous tab keys in turn, since where each
    # press goes is measured as it runs, and the Mac's inert Control keys are judged beside their Command keys.
    def test_the_shortcut_cases_follow_the_system_alone(self) -> None:
        self.assertIn("Control+T adds a selected tab", names(WINDOWS_DESKTOP))
        self.assertIn("Control+T adds a selected tab", names(CHROME_ON_WINDOWS))
        self.assertIn("Control+9 does nothing with 3 tabs", names(CHROME_ON_WINDOWS))
        self.assertIn("Control+T does nothing, then Command+T adds a selected tab", names(MAC_DESKTOP))
        self.assertIn("Control+Shift+T does nothing, then Command+Shift+T brings back the tab closed last",
            names(FIREFOX_ON_MAC))
        self.assertIn("Control+T does nothing, then Command+T adds a selected tab", names(FIREFOX_ON_MAC))
        self.assertEqual(["Control+Tab twice, then Control+Shift+Tab twice go from tab to tab",
            "Shift+Command+] twice, then Shift+Command+[ twice go from tab to tab"],
            [name for name in names(MAC_DESKTOP) if "+" in name and name not in names(FIREFOX_ON_MAC)])
        self.assertEqual([],
            [name for name in names(FIREFOX_ON_MAC) if "+" in name and name not in names(MAC_DESKTOP)])
        self.assertIn("Alt+Left and Alt+Right move the caret by a word", names(MAC_DESKTOP))
        self.assertNotIn("Alt+Left and Alt+Right move the caret by a word", names(WINDOWS_DESKTOP))

    # Each next and previous tab key has a case that starts between two tabs and one that starts at the end of the strip.
    def test_each_cycling_key_has_a_case_inside_the_strip_and_one_at_its_end(self) -> None:
        keys = {CHROME_ON_WINDOWS: [("Control+Tab", "Control+Shift+Tab")],
            MAC_DESKTOP: [("Control+Tab", "Control+Shift+Tab"), ("Shift+Command+]", "Shift+Command+[")]}

        for profile, pairs in keys.items():
            for next_tab, previous_tab in pairs:
                with self.subTest(target=profile.name, key=next_tab):
                    self.assertLessEqual({f"{next_tab} selects the next tab",
                        f"{next_tab} on the last tab selects the first", f"{previous_tab} selects the previous tab",
                        f"{previous_tab} on the first tab selects the last"}, set(names(profile)))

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
