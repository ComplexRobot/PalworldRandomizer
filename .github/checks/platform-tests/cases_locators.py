# Tests of Locators, which finds the app's controls in a tree a driver read, on trees built by hand.
import unittest

from cases.entry_kind import EntryKind
from cases.locators import Locators
from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role
from driver.step_failure import StepFailure
from fakes.controls import button, content, tab


# A tab list holding the controls.
def tab_list(*children: Control) -> Control:
    return Control(Role.TAB_LIST, "", Rectangle(40, 40, 900, 30), "", None, False, False, children)


# Locators on trees built by hand.
class LocatorsTests(unittest.TestCase):
    # Each tab with the button right after it as its close button, then each other button as an Undo item, the last
    # button as the plus.
    def test_the_strip_reads_tabs_undo_items_and_the_plus_in_order(self) -> None:
        close = button("Close tab")
        locators = Locators(content(tab_list(tab("New Tab", False), close, button("Undo"), button("Undo"),
            tab("New Tab", True), button("Close tab"), button("New tab"))))
        strip = locators.strip()

        self.assertEqual((EntryKind.TAB, EntryKind.UNDO_ITEM, EntryKind.UNDO_ITEM, EntryKind.TAB, EntryKind.PLUS),
            strip.kinds)
        self.assertEqual(1, strip.selected_index)
        self.assertEqual("New tab", strip.plus.control.name)
        self.assertIs(close, locators.close_button(strip.tab(0)))
        self.assertEqual(Rectangle(40, 40, 230, 30), strip.tab(0).bounds)

    # A fault: two tabs follow each other, so the first has no close button. Asking for it fails the step.
    def test_a_tab_without_a_button_after_it_has_no_close_button(self) -> None:
        locators = Locators(content(tab_list(tab("New Tab", False), tab("New Tab", True), button("Close tab"),
            button("New tab"))))

        with self.assertRaises(StepFailure) as raised:
            locators.close_button(locators.strip().tab(0))

        self.assertEqual("find the close button of a tab: expected a button right after the tab; last observed none",
            str(raised.exception))

    # A fault: two tabs report themselves selected. No tab counts as the selected one.
    def test_two_selected_tabs_give_no_selected_tab(self) -> None:
        strip = Locators(content(tab_list(tab("New Tab", True), button("Close tab"), tab("New Tab", True),
            button("Close tab"), button("New tab")))).strip()

        self.assertIsNone(strip.selected_index)

    # A fault: the strip holds no plus at its end. Reading it fails the step.
    def test_a_strip_without_the_plus_last_fails(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            Locators(content(tab_list(button("Undo"), tab("New Tab", True), button("Close tab")))).strip()

        self.assertIn(
            "read the tab strip: expected at least one tab and the plus last; last observed button, tab, button",
            str(raised.exception))

    # A fault: two buttons outside the strip share the name Close, as when a driver names a button from its text. The
    # window buttons are refused rather than one picked.
    def test_two_buttons_of_one_window_button_name_fail(self) -> None:
        locators = Locators(content(tab_list(tab("New Tab", True), button("Close tab"), button("New tab")),
            button("Close"), button("Close")))

        with self.assertRaises(StepFailure) as raised:
            locators.window_buttons()

        self.assertEqual("find the window buttons: expected at most one button of each name; last observed Close more "
            "than once", str(raised.exception))

    # A fault: the tree holds no tab list. Finding it fails the step.
    def test_a_tree_without_a_tab_list_fails(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            Locators(content(tab("New Tab", True))).strip()

        self.assertIn("find the tab strip: expected exactly one control with the role tablist; last observed 0",
            str(raised.exception))
