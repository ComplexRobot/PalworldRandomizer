from browsers.order_giver import OrderGiver
from browsers.ordered_page_contents import ORDER_SECONDS
from browsers.page_report import PageReport
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from cases.app_controls import AppControls
from cases.control_state import ControlState
from driver.clock import Clock
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until


# Reads the controls of a page whose report script carries out orders and answers each with a report, and changes its
# storage.
class OrderedAppControls(AppControls):
    # Gives the orders, reads the answers from the reports and waits on the clock.
    def __init__(self, orders: OrderGiver, reports: PageReports, clock: Clock) -> None:
        self._orders = orders
        self._reports = reports
        self._clock = clock

    # AppControls: the state in the answer of the page.
    def read(self, name: str) -> ControlState:
        return self._wait_for_answer(f"read the control {name!r}", self._orders.order_control(name),
            ReportKind.CONTROL).control

    # AppControls: returns once the page has saved the text.
    def save_text(self, name: str, text: str) -> None:
        self._wait_for_answer(f"save {text!r} in the entry {name!r}", self._orders.order_save(name, text),
            ReportKind.SAVED)

    # Waits for the report of the kind that answers the present order, which has the number, takes the order back and
    # returns the report. Fails the step without an answer in ORDER_SECONDS, and shows the errors of the page then. They
    # fail no step at once, because a case can expect an error.
    def _wait_for_answer(self, step: str, number: int, kind: ReportKind) -> PageReport:
        # The answers to the order, none before the page carried it out.
        def answers() -> list[PageReport]:
            return [report for report in self._reports.all() if (report.kind, report.order) == (kind, number)]

        try:
            answered = wait_until(self._clock, step, "the page's answer to the order", answers, bool, ORDER_SECONDS)
        except StepFailure as failure:
            errors = self._reports.errors()

            if errors:
                raise StepFailure(step, "no error of the page", " | ".join(errors)) from failure

            raise
        finally:
            self._orders.withdraw()

        return answered[0]
