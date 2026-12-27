# Contract tests of the state that the page tells after a failure, with a page that answers on the fake clock.
import json
import unittest
from unittest import mock

from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.page_state_reader import STATE_SECONDS, PageStateReader
from browsers.report_kind import ReportKind
from driver.page_account import PageAccount
from fakes.fake_clock import FakeClock
from fakes.page_messages import PageMessages


# PageStateReader on a scripted page.
class PageStateTests(unittest.TestCase):
    # Makes the reader of a page whose report script has started.
    def setUp(self) -> None:
        self.orders = PageOrders()
        self.reports = PageReports()
        self.messages = PageMessages()
        self.clock = FakeClock()
        self.reader = PageStateReader(self.orders, self.reports, self.clock, None)
        self.send(ReportKind.STARTED, Isolated=True)

    # Sends the page's next report.
    def send(self, kind: ReportKind, **fields: object) -> None:
        self.reports.receive(self.messages.next(kind, **fields))

    # The state of a page that answers its order after the first pause of the wait, which takes a second.
    def test_the_state_is_the_answer_of_the_page(self) -> None:
        # Lets a second pass and answers the present order.
        def answer(_: float) -> None:
            self.clock.seconds += 1
            order = json.loads(self.orders.text)
            self.assertEqual({"Number": 1, "Name": None, "Place": None, "Grows": False}, order)
            self.send(ReportKind.STATE, Order=order["Number"], Text="The browser drew 60 frames.")

        with mock.patch.object(self.clock, "sleep", answer):
            account = self.reader.read()

        self.assertEqual(PageAccount("The script of the page runs: it answered after 1.0 seconds.\n"
            "The browser drew 60 frames.", True), account)
        self.assertEqual("", self.orders.text)
        self.assertEqual("order 1 answered with the state of the page", str(self.reports.all()[-1]))

    # A fault: the page stands still. The state says so after STATE_SECONDS, and an answer to another order counts for
    # nothing.
    def test_a_page_that_gives_no_answer_does_not_run(self) -> None:
        self.send(ReportKind.STATE, Order=7, Text="old")

        self.assertEqual(PageAccount("The script of the page does not run: it gave no answer in "
            f"{STATE_SECONDS} seconds.", False), self.reader.read())
        self.assertLess(self.clock.seconds, STATE_SECONDS + 1)
        self.assertEqual("", self.orders.text)

    # A fault: the page never loaded the report script. Nobody waits for its answer.
    def test_a_page_without_the_report_script_is_not_asked(self) -> None:
        self.reports.clear()

        self.assertEqual(PageAccount("The report script never started in the page.", False), self.reader.read())
        self.assertEqual(0, self.clock.seconds)

    # The state of the screen comes first where the driver knows it.
    def test_the_state_of_the_screen_comes_first(self) -> None:
        reader = PageStateReader(self.orders, self.reports, self.clock, lambda: "The screen sleeps.")

        self.assertRegex(reader.read().text, r"^The screen sleeps\.\nThe script of the page does not run")
