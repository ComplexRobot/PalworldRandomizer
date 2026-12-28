# Tests of which cases apply to each target, and of their names.
import unittest
from collections.abc import Callable
from pkgutil import iter_modules
from unittest import mock

import cases
from case_fakes.profiles import PROFILES, WINDOWS_DESKTOP
from cases.browser import Browser
from cases.catalog import cases_for
from cases.docking_cases import DOCKED_CONTENTS_CASE_NAME
from cases.drag_cases import DRAGGED_CONTENTS_CASE_NAME
from cases.operating_system import OperatingSystem
from cases.page_border_cases import BORDER_CONTENTS_CASE_NAME
from cases.page_cases import KEPT_CONTENTS_CASE_NAME
from cases.panel_move_cases import MOVED_CONTENTS_CASE_NAME
from cases.randomizer_cases import CONTROLS_CASE_NAME, SAVING_CASE_NAME
from cases.scroll_cases import GROWN_BOX_CASE_NAME
from cases.target_profile import TargetProfile
from cases.warning_cases import WARNING_CASE_NAME


# Whether the target is a browser and not the desktop app.
def in_a_browser(profile: TargetProfile) -> bool:
    return not profile.is_desktop


# The cases that belong to a system or a browser, each with whether a target gets it. Only Linux pastes on a middle
# click, and Firefox only on one into a text box. The driver of the desktop app brings no contents into its page. Safari
# draws no page on the Macs of GitHub, so it lacks the case that looks at pictures of one. Only Firefox gets the case of
# the wrapped tabs, since the web views of the desktop app are those of the other browsers.
OWN_CASES: dict[str, Callable[[TargetProfile], bool]] = {
    "A middle click on the selected tab pastes nothing":
        lambda profile: profile.operating_system == OperatingSystem.LINUX and profile.browser != Browser.FIREFOX,
    DRAGGED_CONTENTS_CASE_NAME: in_a_browser,
    DOCKED_CONTENTS_CASE_NAME: in_a_browser,
    BORDER_CONTENTS_CASE_NAME: in_a_browser,
    KEPT_CONTENTS_CASE_NAME: in_a_browser,
    MOVED_CONTENTS_CASE_NAME: in_a_browser,
    GROWN_BOX_CASE_NAME: in_a_browser,
    WARNING_CASE_NAME: lambda profile: profile.browser != Browser.SAFARI,
    CONTROLS_CASE_NAME: in_a_browser,
    SAVING_CASE_NAME: in_a_browser,
    "Wrapped tabs leave the language and the settings button at the end of the first row":
        lambda profile: profile.browser == Browser.FIREFOX,
}


# The names of the target's cases.
def names(profile: TargetProfile) -> list[str]:
    return [case.name for case in cases_for(profile)]


# The names of the target's cases without those of the keys, whose names hold a plus and differ between the systems.
def names_without_keys(profile: TargetProfile) -> set[str]:
    return {name for name in names(profile) if "+" not in name}


# The cases of each target.
class CatalogTests(unittest.TestCase):
    # Each group, which is a file *_cases.py beside the catalog, has a case on a target. A group that the catalog leaves
    # out for every target fails here.
    def test_every_group_is_in_the_catalog(self) -> None:
        groups = {f"cases.{module.name}" for module in iter_modules(cases.__path__) if module.name.endswith("_cases")}
        self.assertEqual(groups, {case.run.__module__ for profile in PROFILES for case in cases_for(profile)})

    # A case that any target gets is shared by all of them, unless it is one of OWN_CASES, which each target gets as it
    # says there. A group that the catalog leaves out for one target fails here.
    def test_targets_differ_only_in_the_cases_of_a_system_or_browser(self) -> None:
        shared = set().union(*map(names_without_keys, PROFILES)) - OWN_CASES.keys()

        for profile in PROFILES:
            with self.subTest(profile.name):
                own = {name for name, applies in OWN_CASES.items() if applies(profile)}
                self.assertEqual(shared | own, names_without_keys(profile))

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

        for profile in PROFILES:
            with self.subTest(profile.name):
                expected = mac_cases if profile.operating_system == OperatingSystem.MACOS else windows_cases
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
