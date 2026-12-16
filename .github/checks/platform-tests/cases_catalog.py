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
        self.assertEqual(31, len(names(WINDOWS_DESKTOP)))
        self.assertEqual(40, len(names(MAC_DESKTOP)))
        self.assertEqual(25, len(names(CHROME_ON_WINDOWS)))
        self.assertEqual(34, len(names(FIREFOX_ON_MAC)))

    # The desktop app gets the window's cases, and a browser only the check that the page draws no window button.
    def test_window_controls_stay_out_of_the_browsers(self) -> None:
        self.assertIn("The window buttons maximize, restore and minimize", names(WINDOWS_DESKTOP))
        self.assertIn("A double-click on empty strip space maximizes and restores", names(MAC_DESKTOP))
        self.assertIn("The Close button ends the app with no error", names(LINUX_DESKTOP))
        self.assertNotIn("The Close button ends the app with no error", names(FIREFOX_ON_MAC))
        self.assertNotIn("A browser page shows no window buttons", names(WINDOWS_DESKTOP))
        self.assertIn("A browser page shows no window buttons", names(CHROME_ON_WINDOWS))
        self.assertNotIn("Dragging the strip moves the window", names(CHROME_ON_WINDOWS))

    # A browser gets every key case of its system, since where each press goes is measured as it runs, and the Mac's
    # inert Control keys are judged beside their Command keys.
    def test_the_shortcut_cases_follow_the_system_alone(self) -> None:
        self.assertIn("Control+T adds a selected tab", names(WINDOWS_DESKTOP))
        self.assertIn("Control+T adds a selected tab", names(CHROME_ON_WINDOWS))
        self.assertIn("Control+9 does nothing with 3 tabs", names(CHROME_ON_WINDOWS))
        self.assertIn("Control+T does nothing, then Command+T adds a selected tab", names(MAC_DESKTOP))
        self.assertIn("Control+Shift+T does nothing, then Command+Shift+T brings back the tab closed last",
            names(FIREFOX_ON_MAC))
        self.assertIn("Control+T does nothing, then Command+T adds a selected tab", names(FIREFOX_ON_MAC))
        self.assertEqual([name for name in names(MAC_DESKTOP) if "+" in name],
            [name for name in names(FIREFOX_ON_MAC) if "+" in name])
        self.assertIn("Alt+Left and Alt+Right move the caret by a word", names(MAC_DESKTOP))
        self.assertNotIn("Alt+Left and Alt+Right move the caret by a word", names(WINDOWS_DESKTOP))
        self.assertIn("Shift+Command+] selects the next tab, after the last the first", names(MAC_DESKTOP))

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
