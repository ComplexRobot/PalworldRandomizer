# Contract tests of the values a driver reports: a control tree's order and outline, and a rectangle's center.
import unittest

from driver.control import Control
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from fakes.controls import button, content, tab


# The values a driver reports.
class ControlTests(unittest.TestCase):
    # A walk yields a control before the controls it holds, and those in their order, depth first.
    def test_a_walk_yields_a_control_then_what_it_holds_depth_first(self) -> None:
        strip = Control(Role.TAB_LIST, "Tabs", Rectangle(40, 40, 900, 30), "", None, False, False,
            (tab("First", True), tab("Second", False)))
        root = content(strip, button("New tab"))

        self.assertEqual(["Palworld Randomizer", "Tabs", "First", "Second", "New tab"],
            [control.name for control in root.walk()])

    # The outline gives one line per control, indented by depth, with its role, name, value, caret, states and place.
    def test_the_outline_indents_each_control_by_its_depth_and_names_its_state(self) -> None:
        search = Control(Role.TEXT_BOX, "Search", Rectangle(300, 100, 400, 30), "pal", 3, True, False, ())
        root = content(tab("New Tab", True), search)

        self.assertEqual([
            "document 'Palworld Randomizer' value '' at 40,40 size 900x600",
            "    tab 'New Tab' value '' selected at 40,40 size 200x30",
            "    textbox 'Search' value 'pal' caret 3 focused at 300,100 size 400x30",
        ], list(root.outline(0)))

    # The center of a rectangle is halfway across and halfway down.
    def test_the_center_of_a_rectangle_is_its_middle(self) -> None:
        self.assertEqual(Point(140, 55), Rectangle(40, 40, 200, 30).center)
