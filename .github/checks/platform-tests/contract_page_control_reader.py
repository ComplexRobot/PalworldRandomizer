# Contract tests of PageControlReader, which roots the controls of a browser window at its page, on trees built by hand
# and on the simulated app's page.
import unittest
from itertools import chain, repeat
from unittest import mock

from browsers.page_control_reader import PageControlReader
from case_fakes.simulated_dates import SimulatedDates
from case_fakes.simulated_docks import SimulatedDocks
from case_fakes.simulated_languages import SimulatedLanguages
from case_fakes.simulated_layout import SimulatedLayout
from case_fakes.simulated_tab import SimulatedTab
from cases.locators import Locators
from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role
from driver.step_failure import StepFailure
from driver.synchronizer import Synchronizer
from driver.transient_error import TransientError
from fakes.controls import button, content
from fakes.fake_control_reader import FakeControlReader
from fakes.fake_target import FakeTarget

WINDOW = Rectangle(0, 0, 1000, 700)

# The seconds for which the page has to stay in the tests of a hold.
HOLD_SECONDS = 2


# A control of the role that holds the children.
def holder(role: Role, *children: Control) -> Control:
    return Control(role, "", WINDOW, children=children)


# The page of the simulated app with the number of tabs, the last one selected with the text in its search box.
def app_page(tab_count: int, text: str) -> Control:
    tabs = [SimulatedTab() for _ in range(tab_count)]
    tabs[-1].type_text(text)
    return SimulatedLayout(WINDOW, tabs, tabs[-1], None, False, SimulatedLanguages(frozenset()),
        SimulatedDates(frozenset()), None, frozenset(), SimulatedDocks(tabs[-1])).root


# PageControlReader on browser windows that hold these controls.
class PageControlReaderTests(unittest.TestCase):
    # Reads the page of a window of the role that holds the children.
    def read(self, *children: Control, window: Role = Role.OTHER) -> Control:
        reader = FakeControlReader([])
        reader.root = holder(window, *children)
        return PageControlReader(reader).read_controls()

    # Requires the page to stay for HOLD_SECONDS, and returns it. The reads of the browser window find these windows in
    # turn, and the last one from then on.
    def hold(self, page: Control, *windows: Control) -> Control:
        fake = FakeTarget()
        fake.app.start()
        reads = chain(windows, repeat(windows[-1]))

        with mock.patch.object(fake.control_reader, "read_controls", side_effect=reads):
            return Synchronizer(fake.clock, fake.app).hold("open a list", "the page",
                PageControlReader(fake.control_reader).read_controls, lambda root: root is page, HOLD_SECONDS)

    # The browser's own tab strip, address bar and buttons carry the roles and names of the app's. The cases find the
    # app's alone.
    def test_a_toolbar_control_named_like_one_of_the_page_is_not_read(self) -> None:
        page = app_page(1, "pal")
        toolbar = holder(Role.OTHER, *app_page(2, "http://127.0.0.1/").children)

        root = self.read(toolbar, holder(Role.OTHER, page))

        self.assertIs(page, root)
        self.assertEqual("pal", Locators(root).search_box().value)
        self.assertEqual(1, len(Locators(root).strip().tabs))

    # A system that gives its window the role of a document, as the Mac's reader does, still gives the page's.
    def test_the_window_itself_is_no_page(self) -> None:
        page = content(button("Close"))

        self.assertIs(page, self.read(button("Close"), page, window=Role.DOCUMENT))

    # A document inside the page belongs to the page.
    def test_a_document_inside_the_page_is_no_second_page(self) -> None:
        page = content(content())

        self.assertIs(page, self.read(page))

    # A fault: the window shows no page. The read fails and names what the window holds.
    def test_a_window_without_a_document_fails(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            self.read(button("Reload"))

        self.assertIn("find the page: expected exactly one document in the browser window; last observed 0 documents "
            "in\nother", str(raised.exception))
        self.assertIn("button 'Reload'", str(raised.exception))

    # A fault: the window shows two pages, such as the app's and a side panel's. The read fails rather than picking one,
    # with an error after which a wait and a hold read again.
    def test_a_window_with_two_documents_fails(self) -> None:
        with self.assertRaises(TransientError) as raised:
            self.read(content(button("New tab")), holder(Role.OTHER, content()))

        self.assertIn("last observed 2 documents in\n", str(raised.exception))

    # The browser lists a second document at one read of a hold. The hold reads again and passes.
    def test_a_hold_goes_on_after_one_read_with_two_documents(self) -> None:
        page = content(button("New tab"))
        one, two = holder(Role.OTHER, page), holder(Role.OTHER, page, content())

        self.assertIs(page, self.hold(page, one, two, one))

    # A fault: the window shows two pages at each read of a hold. The hold fails and says so.
    def test_a_hold_on_a_window_with_two_documents_fails(self) -> None:
        page = content(button("New tab"))

        with self.assertRaises(StepFailure) as raised:
            self.hold(page, holder(Role.OTHER, page, content()))

        self.assertIn(f"open a list: expected the page for {HOLD_SECONDS} seconds; last observed find the page: "
            "expected exactly one document in the browser window; last observed 2 documents in\n",
            str(raised.exception))

    # A fault: the window shows no page at one read of a hold. The hold fails at once, since the page did not stay.
    def test_a_hold_fails_at_one_read_without_a_document(self) -> None:
        page = content(button("New tab"))
        one = holder(Role.OTHER, page)

        with self.assertRaisesRegex(StepFailure, "last observed 0 documents in"):
            self.hold(page, one, holder(Role.OTHER), one)
