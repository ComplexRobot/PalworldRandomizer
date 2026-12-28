# Contract tests of the reader of the controls of the app and of what changes the storage of its page, with a page that
# answers on the fake clock.
import json
import unittest
from unittest import mock

from browsers.ordered_app_controls import OrderedAppControls
from browsers.ordered_page_storage import OrderedPageStorage
from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from cases.control_state import ControlState
from driver.step_failure import StepFailure
from fakes.fake_clock import FakeClock
from fakes.scripted_page import ScriptedPage

# The name of the control, and that of the entry in the storage with its text.
NAME = "Human Rarity"
ENTRY = "Settings.json"
TEXT = "{"

# The state of the control, and the fields in which the page tells it.
STATE = ControlState(count=1, value="4", selected="4", disabled=False, focused=True, reachable=True, left=10.5, top=20,
    width=30, height=40, page_width=800)
FIELDS = {"Count": 1, "Value": "4", "Selected": "4", "Disabled": False, "Focused": True, "Reachable": True,
    "Left": 10.5, "Top": 20, "Width": 30, "Height": 40, "PageWidth": 800}


# The reports with which the page answers each kind of order.
ANSWERS = {"Control": (ReportKind.CONTROL, FIELDS), "Save": (ReportKind.SAVED, {})}


# OrderedAppControls and OrderedPageStorage on a scripted page.
class AppControlsTests(unittest.TestCase):
    # Makes both for a page that answers nothing.
    def setUp(self) -> None:
        self.orders = PageOrders()
        self.page = ScriptedPage(reports := PageReports())
        self.clock = FakeClock()
        self.controls = OrderedAppControls(self.orders, reports, self.clock)
        self.storage = OrderedPageStorage(self.orders, reports, self.clock)

    # A read gets the state in the answer, and a text is saved once the page says so. An error of the page, which a case
    # can expect, fails neither, and no order is left after them.
    def test_each_order_gets_its_own_answer(self) -> None:
        taken: list[dict[str, object]] = []

        # Takes the present order in a pause of the wait, and answers it by its kind.
        def answer(_: float) -> None:
            order = json.loads(self.orders.text)
            taken.append(order)
            kind, fields = ANSWERS[order["Kind"]]
            self.page.send(kind, Order=order["Number"], **fields)

        self.page.send(ReportKind.ERROR, Text="an expected error")

        with mock.patch.object(self.clock, "sleep", answer):
            self.assertEqual(STATE, self.controls.read(NAME))
            self.storage.save_text(ENTRY, TEXT)

        self.assertEqual([{"Number": 1, "Kind": "Control", "Name": NAME},
            {"Number": 2, "Kind": "Save", "Name": ENTRY, "Text": TEXT}], taken)
        self.assertEqual("", self.orders.text)

    # A fault: the page fails to save the text. The step fails and names the error.
    def test_a_text_that_is_not_saved_fails_the_step(self) -> None:
        self.page.send(ReportKind.ERROR, Text="QuotaExceededError")

        with self.assertRaisesRegex(StepFailure, "save '{' in the entry 'Settings.json': expected no error of the "
            "page; last observed QuotaExceededError"):
            self.storage.save_text(ENTRY, TEXT)

        self.assertEqual("", self.orders.text)
