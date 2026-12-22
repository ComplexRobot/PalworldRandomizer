# Contract tests of PageControlReader, which roots the controls of a browser window at its page, on trees built by hand.
import unittest

from browsers.page_control_reader import PageControlReader
from cases.locators import Locators
from driver.control import Control
from driver.rectangle import Rectangle
from driver.role import Role
from driver.step_failure import StepFailure
from fakes.controls import button, content, tab
from fakes.fake_control_reader import FakeControlReader


# A control of the role that holds the children.
def holder(role: Role, *children: Control) -> Control:
    return Control(role, "", Rectangle(0, 0, 1000, 700), "", None, False, False, children)


# A text box of the name and value.
def text_box(name: str, value: str) -> Control:
    return Control(Role.TEXT_BOX, name, Rectangle(100, 100, 300, 30), value, None, False, False, ())


# PageControlReader on browser windows built by hand.
class PageControlReaderTests(unittest.TestCase):
    # Reads the page of a window of the role that holds the children.
    def read(self, *children: Control, window: Role = Role.OTHER) -> Control:
        reader = FakeControlReader([])
        reader.root = holder(window, *children)
        return PageControlReader(reader).read_controls()

    # The browser's own tab strip, address bar and button carry the roles and names of the app's. The cases find the
    # app's alone.
    def test_a_toolbar_control_named_like_one_of_the_page_is_not_read(self) -> None:
        page = content(holder(Role.TAB_LIST, tab("New Tab", True), button("New tab")), text_box("Search", "pal"))
        toolbar = holder(Role.OTHER, holder(Role.TAB_LIST, tab("New Tab", False), tab("New Tab", True),
            button("New tab")), text_box("Search", "http://127.0.0.1/"))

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

    # A fault: the window shows two pages, such as the app's and a side panel's. The read fails rather than picking one.
    def test_a_window_with_two_documents_fails(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            self.read(content(button("New tab")), holder(Role.OTHER, content()))

        self.assertIn("last observed 2 documents in\n", str(raised.exception))
