# Contract tests of the contents that the cases bring into the page, with a page that answers on the fake clock.
import json
import unittest
from collections.abc import Callable
from unittest import mock

from browsers.ordered_page_access import ORDER_SECONDS
from browsers.ordered_page_contents import OrderedPageContents
from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from cases.contents_state import ContentsState
from driver.step_failure import StepFailure
from fakes.fake_clock import FakeClock
from fakes.scripted_page import ScriptedPage

# The name of the contents, and the selector of the element that gets them.
NAME = "Text box"
SELECTOR = ".page"

# The text in their text box, the word of it that is selected and how far their box is scrolled down.
TYPED_WORDS = "one two"
SELECTED_WORD = "two"
DOWN = 30.5

# Their state, and the fields in which the page tells it.
STATE = ContentsState(True, TYPED_WORDS, SELECTED_WORD, 0, DOWN, NAME)
FIELDS = {"Shown": True, "Text": TYPED_WORDS, "Selected": SELECTED_WORD, "Right": 0, "Down": DOWN, "Focused": NAME}


# OrderedPageContents on a scripted page.
class PageContentsTests(unittest.TestCase):
    # Makes contents of a page that answers nothing.
    def setUp(self) -> None:
        self.orders = PageOrders()
        self.reports = PageReports()
        self.page = ScriptedPage(self.reports)
        self.clock = FakeClock()
        self.contents = OrderedPageContents(self.orders, self.reports, self.clock)

    # Lets the page act on each present order in every pause of the wait, and returns the orders that it got.
    def let_page(self, act: Callable[[dict[str, object]], None]) -> list[dict[str, object]]:
        taken: list[dict[str, object]] = []

        # Lets the time pass, and hands the page the present order.
        def sleep(seconds: float) -> None:
            self.clock.seconds += seconds
            taken.append(json.loads(self.orders.text))
            act(taken[-1])

        patch = mock.patch.object(self.clock, "sleep", sleep)
        patch.start()
        self.addCleanup(patch.stop)
        return taken

    # Each order gets the state of its own answer, and none is left after it.
    def test_each_order_gets_its_own_answer(self) -> None:
        # Answers the order, and tells another text in the answer to the last one.
        def answer(order: dict[str, object]) -> None:
            text = {"Text": "other"} if order["Number"] == 3 else {}
            self.page.send(ReportKind.CONTENTS, Order=order["Number"], **FIELDS | text)

        taken = self.let_page(answer)

        self.contents.put(SELECTOR, NAME, True)
        self.assertEqual(STATE, self.contents.read(NAME))
        self.assertEqual("other", self.contents.read(NAME).text)
        self.assertEqual([{"Number": 1, "Kind": "Put", "Name": NAME, "Selector": SELECTOR, "Grows": True},
            {"Number": 2, "Kind": "Read", "Name": NAME}, {"Number": 3, "Kind": "Read", "Name": NAME}], taken)
        self.assertEqual("", self.orders.text)

    # A fault: the page fails to carry out the order. The step fails at once and names the error.
    def test_an_order_that_fails_in_the_page_fails_the_step(self) -> None:
        self.let_page(lambda order: self.page.send(ReportKind.ERROR, Text="Error: The page shows 0 elements"))

        with self.assertRaisesRegex(StepFailure, r"put the contents 'Text box' into \.panel: expected no error of the "
            "page; last observed Error: The page shows 0 elements"):
            self.contents.put(".panel", NAME)

        self.assertLess(self.clock.seconds, ORDER_SECONDS)
        self.assertEqual("", self.orders.text)

    # A fault: the page answers another order alone. The step fails after ORDER_SECONDS.
    def test_an_order_without_its_answer_fails_the_step(self) -> None:
        self.page.send(ReportKind.CONTENTS, Order=7, **FIELDS)

        with self.assertRaisesRegex(StepFailure, "read the contents 'Text box': expected the page's answer to the "
            f"order within {ORDER_SECONDS} seconds"):
            self.contents.read(NAME)

        self.assertEqual("", self.orders.text)
