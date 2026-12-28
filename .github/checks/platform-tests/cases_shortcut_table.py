# Tests of the shortcut table of the cases, of the keys that the cases press, and of the headless tests named for a key
# a browser keeps.
import re
import unittest
from pathlib import Path

from case_fakes.profiles import CHROME_ON_WINDOWS, SAFARI_ON_MAC
from case_fakes.simulated_target import SimulatedTarget
from cases.case_context import TAB_WORDS
from cases.catalog import cases_for
from cases.headless_tests import CYCLING_TESTS, MAC_CONTROL_TESTS, MAC_CYCLING_TESTS, headless_tests
from cases.operating_system import OperatingSystem
from cases.shortcut import Shortcut
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import inert_shortcuts, shortcut_for, shortcuts
from driver.key import Key

# The headless tests of the app's key handling, which a key a browser keeps falls back on.
UI_FOLDER = Path(__file__).resolve().parents[3].joinpath("PalworldRandomizer.DomRenderer", "UI")
SHORTCUT_TESTS = (UI_FOLDER.joinpath("Tabs", "TabShortcuts.test.tsx"),
    UI_FOLDER.joinpath("History", "HistoryShortcuts.test.tsx"))


# The texts of the system's shortcuts of the action, in the table's order.
def texts(system: OperatingSystem, action: ShortcutAction) -> list[str]:
    return [shortcut.text for shortcut in shortcuts(system) if shortcut.action == action]


# The shortcut table and the keys the browsers keep.
class ShortcutTableTests(unittest.TestCase):
    # New tab, close tab, restore and the digits take Command on the Mac and Control on Windows and Linux.
    def test_the_tab_keys_take_command_on_the_mac_and_control_elsewhere(self) -> None:
        self.assertEqual(["Command+T"], texts(OperatingSystem.MACOS, ShortcutAction.NEW_TAB))
        self.assertEqual(["Command+W"], texts(OperatingSystem.MACOS, ShortcutAction.CLOSE_TAB))
        self.assertEqual(["Command+Shift+T"], texts(OperatingSystem.MACOS, ShortcutAction.RESTORE_TAB))
        self.assertEqual([f"Command+{number}" for number in range(1, 10)],
            texts(OperatingSystem.MACOS, ShortcutAction.SELECT_TAB))

        for system in (OperatingSystem.WINDOWS, OperatingSystem.LINUX):
            self.assertEqual(["Control+T"], texts(system, ShortcutAction.NEW_TAB))
            self.assertEqual(["Control+Shift+T"], texts(system, ShortcutAction.RESTORE_TAB))
            self.assertEqual([f"Control+{number}" for number in range(1, 10)],
                texts(system, ShortcutAction.SELECT_TAB))

    # Control+Tab cycles on every system, and the Mac adds Shift+Command+] and [.
    def test_next_and_previous_tab_add_the_brackets_on_the_mac(self) -> None:
        self.assertEqual(["Control+Tab", "Shift+Command+]"], texts(OperatingSystem.MACOS, ShortcutAction.NEXT_TAB))
        self.assertEqual(["Control+Shift+Tab", "Shift+Command+["],
            texts(OperatingSystem.MACOS, ShortcutAction.PREVIOUS_TAB))
        self.assertEqual(["Control+Tab"], texts(OperatingSystem.WINDOWS, ShortcutAction.NEXT_TAB))
        self.assertEqual(["Control+Shift+Tab"], texts(OperatingSystem.LINUX, ShortcutAction.PREVIOUS_TAB))

    # Back and forward are Command+[ and ] on the Mac and Alt+Left and Right elsewhere, and only the Mac moves the caret
    # by a word with Option.
    def test_back_forward_and_the_word_moves_follow_the_system(self) -> None:
        self.assertEqual(["Command+["], texts(OperatingSystem.MACOS, ShortcutAction.BACK))
        self.assertEqual(["Command+]"], texts(OperatingSystem.MACOS, ShortcutAction.FORWARD))
        self.assertEqual(["Alt+Left"], texts(OperatingSystem.WINDOWS, ShortcutAction.BACK))
        self.assertEqual(["Alt+Right"], texts(OperatingSystem.LINUX, ShortcutAction.FORWARD))
        self.assertEqual(["Alt+Left"], texts(OperatingSystem.MACOS, ShortcutAction.MOVE_WORD_LEFT))
        self.assertEqual([], texts(OperatingSystem.WINDOWS, ShortcutAction.MOVE_WORD_LEFT))

    # On the Mac, Control stops working for new tab, close tab, restore and the digits; elsewhere no key does.
    def test_control_stops_working_only_on_the_mac_and_only_for_the_tab_keys(self) -> None:
        inert = [shortcut.text for shortcut in inert_shortcuts(OperatingSystem.MACOS)]

        self.assertEqual(["Control+T", "Control+W", "Control+Shift+T",
            *(f"Control+{number}" for number in range(1, 10))], inert)
        self.assertEqual((), inert_shortcuts(OperatingSystem.WINDOWS))
        self.assertEqual((), inert_shortcuts(OperatingSystem.LINUX))

    # shortcut_for gives the first shortcut of the action.
    def test_shortcut_for_gives_the_first_shortcut_of_the_action(self) -> None:
        self.assertEqual(Shortcut((Key.CONTROL, Key.TAB), ShortcutAction.NEXT_TAB),
            shortcut_for(OperatingSystem.MACOS, ShortcutAction.NEXT_TAB))

    # The cases in a browser press every key of its system, and on the Mac the inert Control key beside each Command key
    # that acts on the three tabs.
    def test_the_cases_press_every_key_of_the_system(self) -> None:
        for profile in (CHROME_ON_WINDOWS, SAFARI_ON_MAC):
            with self.subTest(profile.name):
                pressed = {press.chord for case in cases_for(profile)
                    for press in SimulatedTarget(profile).run_case(case.name)}
                inert = {shortcut.text for shortcut in inert_shortcuts(profile.operating_system)
                    if (shortcut.counterpart.tab_number or 0) <= len(TAB_WORDS)}
                self.assertEqual({shortcut.text for shortcut in shortcuts(profile.operating_system)} | inert, pressed)

    # Every key of a system names at least one headless test for a browser that keeps it, and each name is a test in one
    # of the files of SHORTCUT_TESTS, so that a kept key never passes on a test that does not exist.
    def test_every_key_names_headless_tests_that_exist(self) -> None:
        declared = {name for file in SHORTCUT_TESTS
            for name in re.findall(r'^await test\("([^"]+)", ', file.read_text(encoding="utf-8"), re.MULTILINE)}

        for system in OperatingSystem:
            for shortcut in shortcuts(system):
                with self.subTest(system=system.name, key=shortcut.text):
                    named = headless_tests(system, shortcut)
                    self.assertTrue(named)
                    self.assertLessEqual(set(named), declared)

        self.assertLessEqual(set(MAC_CONTROL_TESTS), declared)

    # The keys with Tab name the test that presses them on each system, and the Mac's brackets their own.
    def test_each_cycling_key_names_the_test_that_presses_it(self) -> None:
        cycling = [(system, shortcut) for system in OperatingSystem for shortcut in shortcuts(system)
            if shortcut.action in (ShortcutAction.NEXT_TAB, ShortcutAction.PREVIOUS_TAB)]

        for system, shortcut in cycling:
            with self.subTest(system=system.name, key=shortcut.text):
                self.assertEqual(CYCLING_TESTS if Key.TAB in shortcut.chord else MAC_CYCLING_TESTS,
                    headless_tests(system, shortcut))
