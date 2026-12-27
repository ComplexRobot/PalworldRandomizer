# Tests of Locators, which finds the app's controls in a tree a driver read, on trees built by hand.
import unittest
from dataclasses import replace

from cases.entry_kind import EntryKind
from cases.locators import Locators
from cases.window_button import RESTORE, WindowButton
from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role
from driver.step_failure import StepFailure
from fakes.controls import SEARCH_BOX, button, content, tab


# The distance between two controls of a strip, from the left of one to that of the next, and the area of each.
STEP = 100
AREA = Rectangle(40, 40, 90, 30)

# The name of the tab list and of the group with the buttons of the strip.
STRIP_NAME = "Open tabs"


# The control with the name of the strip that holds the controls.
def holder(role: Role, controls: list[Control]) -> Control:
    return Control(role, STRIP_NAME, Rectangle(40, 40, 900, 30), children=tuple(controls))


# The strip of the rows of controls, each row side by side below the one before: the tab list with the tabs and the
# group with the buttons.
def strip_of(*rows: list[Control]) -> tuple[Control, Control]:
    placed = [replace(control, bounds=Rectangle(AREA.left + place * STEP, AREA.top + row * STEP, AREA.width,
        AREA.height)) for row, controls in enumerate(rows) for place, control in enumerate(controls)]
    return (holder(Role.TAB_LIST, [control for control in placed if control.role == Role.TAB]),
        holder(Role.OTHER, [control for control in placed if control.role == Role.BUTTON]))


# Locators on trees built by hand.
class LocatorsTests(unittest.TestCase):
    # Each tab with the button right after it as its close button, then each other button as an Undo item, the last
    # button as the plus.
    def test_the_strip_reads_tabs_undo_items_and_the_plus_in_order(self) -> None:
        strip = Locators(content(*strip_of([tab("New Tab", False), button("Close tab"), button("Undo"),
            button("Undo"), tab("New Tab", True), button("Close tab"), button("New tab")]))).strip()

        self.assertEqual((EntryKind.TAB, EntryKind.UNDO_ITEM, EntryKind.UNDO_ITEM, EntryKind.TAB, EntryKind.PLUS),
            strip.kinds)
        self.assertEqual(1, strip.selected_index)
        self.assertEqual("New tab", strip.plus.control.name)
        self.assertEqual(Rectangle(140, 40, 90, 30), strip.tab(0).require_close_button().bounds)
        self.assertEqual(Rectangle(40, 40, 190, 30), strip.tab(0).bounds)

    # The entries of a second row come after those of the first, although they start further left.
    def test_a_second_row_comes_after_the_first(self) -> None:
        strip = Locators(content(*strip_of([tab("New Tab", False), button("Close tab"), button("Undo")],
            [tab("New Tab", True), button("Close tab"), button("New tab")]))).strip()

        self.assertEqual((EntryKind.TAB, EntryKind.UNDO_ITEM, EntryKind.TAB, EntryKind.PLUS), strip.kinds)
        self.assertEqual(1, strip.selected_index)

    # A fault: two tabs follow each other, so the first has no close button. Asking for it fails the step.
    def test_a_tab_without_a_button_after_it_has_no_close_button(self) -> None:
        strip = Locators(content(*strip_of([tab("New Tab", False), tab("New Tab", True), button("Close tab"),
            button("New tab")]))).strip()

        with self.assertRaises(StepFailure) as raised:
            strip.tab(0).require_close_button()

        self.assertEqual("find the close button of a tab: expected a button right after the tab; last observed none",
            str(raised.exception))

    # A fault: two tabs report themselves selected. No tab counts as the selected one.
    def test_two_selected_tabs_give_no_selected_tab(self) -> None:
        strip = Locators(content(*strip_of([tab("New Tab", True), button("Close tab"), tab("New Tab", True),
            button("Close tab"), button("New tab")]))).strip()

        self.assertIsNone(strip.selected_index)

    # A fault: the strip holds no plus at its end. Reading it fails the step.
    def test_a_strip_without_the_plus_last_fails(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            Locators(content(*strip_of([button("Undo"), tab("New Tab", True), button("Close tab")]))).strip()

        self.assertIn(
            "read the tab strip: expected at least one tab and the plus last; last observed button, tab, button",
            str(raised.exception))

    # A fault: the tab list holds the buttons, which ARIA does not allow. Reading the strip fails the step.
    def test_buttons_in_the_tab_list_are_no_part_of_the_strip(self) -> None:
        tab_list = holder(Role.TAB_LIST, [tab("New Tab", True), button("Close tab"), button("New tab")])

        with self.assertRaises(StepFailure) as raised:
            Locators(content(tab_list, holder(Role.OTHER, []))).strip()

        self.assertIn("read the tab strip: expected at least one tab and the plus last; last observed tab",
            str(raised.exception))

    # A fault: two buttons outside the strip share the name Close, as when a driver names a button from its text. The
    # window buttons are refused rather than one picked.
    def test_two_buttons_of_one_window_button_name_fail(self) -> None:
        locators = Locators(content(*strip_of([tab("New Tab", True), button("Close tab"), button("New tab")]),
            button("Close"), button("Close")))

        with self.assertRaises(StepFailure) as raised:
            locators.window_buttons()

        self.assertEqual("find the window buttons: expected at most one button of each name; last observed Close more "
            "than once", str(raised.exception))

    # The maximize button is found by the name that it has in a maximized window. A fault: a second button has its other
    # name, and the window buttons are refused.
    def test_the_maximize_button_is_found_by_either_name(self) -> None:
        strip = strip_of([tab("New Tab", True), button("Close tab"), button("New tab")])
        restore = button(RESTORE)
        self.assertIs(restore, Locators(content(*strip, restore)).window_button(WindowButton.MAXIMIZE))

        with self.assertRaises(StepFailure) as raised:
            Locators(content(*strip, restore, button(WindowButton.MAXIMIZE.value))).window_buttons()

        self.assertIn("last observed Maximize more than once", str(raised.exception))

    # The text box of a name is found beside others. A fault: two text boxes have the name, or none. Finding it fails.
    def test_a_text_box_is_found_by_its_name_alone(self) -> None:
        other = replace(SEARCH_BOX, name="Other")
        locators = Locators(content(other, SEARCH_BOX, button("Other")))
        self.assertIs(other, locators.text_box("Other"))

        for count, root in ((0, content(other)), (2, content(SEARCH_BOX, SEARCH_BOX))):
            with self.subTest(count=count):
                with self.assertRaisesRegex(StepFailure, "find the text box 'Search': expected exactly one text box "
                    f"with the label; last observed {count}"):
                    Locators(root).text_box("Search")

    # The dropdown is found beside a button with the same name. A fault: the tree holds only the button.
    def test_the_dropdown_is_found_by_its_label(self) -> None:
        dropdown = Control(Role.COMBO_BOX, "Language", AREA, "Deutsch")
        self.assertIs(dropdown, Locators(content(button("Language"), dropdown)).dropdown("Language"))

        with self.assertRaises(StepFailure) as raised:
            Locators(content(button("Language"))).dropdown("Language")

        self.assertEqual("find the dropdown 'Language': expected exactly one dropdown with the label; last observed 0",
            str(raised.exception))

    # The text box is found beside a control with the same name. A fault: two text boxes have the label.
    def test_the_text_box_is_found_by_its_label(self) -> None:
        text_box = Control(Role.TEXT_BOX, "Example", AREA, "12/31/2026")
        self.assertIs(text_box, Locators(content(button("Example"), text_box)).text_box("Example"))

        with self.assertRaises(StepFailure) as raised:
            Locators(content(text_box, text_box)).text_box("Example")

        self.assertEqual("find the text box 'Example': expected exactly one text box with the label; last observed 2",
            str(raised.exception))

    # The page shows from the bottom of the strip to the bottom of the window's content, although it reaches further
    # both ways, and the label of its tab is not taken for it. A fault: the tree holds that label alone. Finding the
    # page fails the step.
    def test_a_page_shows_between_the_strip_and_the_bottom_of_the_window(self) -> None:
        strip = strip_of([tab("Settings", True), button("Close tab"), button("New tab")])
        label = Control(Role.OTHER, "Settings", AREA)
        page = Control(Role.OTHER, "Settings", Rectangle(40, 50, 900, 800))
        self.assertEqual(Rectangle(40, 70, 900, 570), Locators(content(*strip, label, page)).page_area("Settings"))

        with self.assertRaisesRegex(StepFailure, "find the page 'Settings': expected a page with the title below the "
            "tab strip"):
            Locators(content(*strip, label)).page_area("Settings")

    # A fault: the tree holds no tab list. Finding it fails the step.
    def test_a_tree_without_a_tab_list_fails(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            Locators(content(tab("New Tab", True))).strip()

        self.assertIn("find the tab strip: expected exactly one control with the role tablist; last observed 0",
            str(raised.exception))
