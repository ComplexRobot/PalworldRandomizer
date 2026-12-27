# Tests of SimulatedDocks, the docked tabs of the simulated app: their edges, the places of their pages and the tab in
# the middle.
import unittest

from case_fakes.simulated_docks import SimulatedDocks
from case_fakes.simulated_tab import SimulatedTab
from cases.window_edge import WindowEdge
from driver.rectangle import Rectangle

# The area of the pages. A docked tab takes a third of its width or height.
PAGES = Rectangle(0, 0, 900, 600)


# The docks of an app with three tabs, the last one in use.
class DockedTabsTests(unittest.TestCase):
    # Adds the tabs one after the other.
    def setUp(self) -> None:
        self.tabs = [SimulatedTab(text) for text in ("one", "two", "three")]
        first, second, third = self.tabs
        self.docks = SimulatedDocks(first)
        self.docks.use(second)
        self.docks.use(third)

    # The place of the page of each tab that shows, by the text of the tab, while the closed tabs are not open.
    def places(self, *closed: SimulatedTab) -> dict[str, Rectangle]:
        open_tabs = [tab for tab in self.tabs if tab not in closed]
        return {tab.text: place for tab, place in self.docks.places(PAGES, open_tabs).items()}

    # Without a docked tab, the tab in use covers the whole area.
    def test_the_tab_in_use_shows_alone_without_a_docked_tab(self) -> None:
        self.assertEqual({"three": PAGES}, self.places())
        self.assertIsNone(self.docks.edge_of(self.tabs[0]))

    # A docked tab takes a third of the area at each edge, and the middle the rest.
    def test_a_docked_tab_shows_at_its_edge(self) -> None:
        for edge, docked, middle in ((WindowEdge.LEFT, Rectangle(0, 0, 300, 600), Rectangle(300, 0, 600, 600)),
            (WindowEdge.RIGHT, Rectangle(600, 0, 300, 600), Rectangle(0, 0, 600, 600)),
            (WindowEdge.TOP, Rectangle(0, 0, 900, 200), Rectangle(0, 200, 900, 400)),
            (WindowEdge.BOTTOM, Rectangle(0, 400, 900, 200), Rectangle(0, 0, 900, 400))):
            with self.subTest(edge.value):
                self.docks.dock(self.tabs[0], edge)

                self.assertEqual({"one": docked, "three": middle}, self.places())
                self.assertEqual(edge, self.docks.edge_of(self.tabs[0]))

    # Of two tabs at one edge, the one that docked last stands at the edge itself.
    def test_the_tab_docked_last_stands_at_the_edge_itself(self) -> None:
        self.docks.dock(self.tabs[0], WindowEdge.LEFT)
        self.docks.dock(self.tabs[1], WindowEdge.LEFT)

        self.assertEqual({"two": Rectangle(0, 0, 300, 600), "one": Rectangle(300, 0, 200, 600),
            "three": Rectangle(500, 0, 400, 600)}, self.places())

    # A docked tab has the share that a border gave it, also when it closed meanwhile, until it docks again.
    def test_a_docked_tab_keeps_the_share_that_a_border_gave_it(self) -> None:
        first, _, _ = self.tabs
        self.docks.dock(first, WindowEdge.LEFT)
        self.docks.set_share(first, 0.5)
        self.assertEqual({"three": PAGES}, self.places(first))
        self.assertEqual({"one": Rectangle(0, 0, 450, 600), "three": Rectangle(450, 0, 450, 600)}, self.places())
        self.docks.dock(first, WindowEdge.LEFT)
        self.assertEqual(Rectangle(0, 0, 300, 600), self.places()["one"])

    # The middle shows the tab that was in use last of those that are not docked, and none when every one is docked.
    def test_the_middle_shows_the_undocked_tab_last_in_use(self) -> None:
        first, second, third = self.tabs
        self.docks.dock(third, WindowEdge.TOP)
        self.assertIs(second, self.docks.middle(self.tabs))
        self.docks.use(first)
        self.assertIs(first, self.docks.middle(self.tabs))
        self.docks.dock(first, WindowEdge.TOP)
        self.docks.dock(second, WindowEdge.TOP)
        self.assertIsNone(self.docks.middle(self.tabs))

    # A docked tab that closed leaves its place to the others and has it again once it is open again. A tab that is
    # brought back to the middle has none.
    def test_a_docked_tab_comes_back_to_its_place(self) -> None:
        first, _, _ = self.tabs
        self.docks.dock(first, WindowEdge.RIGHT)
        before = self.places()
        self.assertEqual({"three": PAGES}, self.places(first))
        self.assertEqual(before, self.places())
        self.docks.undock(first)
        self.assertEqual({"three": PAGES}, self.places())
