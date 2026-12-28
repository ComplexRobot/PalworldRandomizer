from collections.abc import Callable

from browsers.order_giver import OrderGiver
from browsers.page_report import PageReport
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from driver.clock import Clock
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until

# The most real seconds that the page may take to carry out an order.
ORDER_SECONDS = 10.0


# Works on a page that the test server of reporting_server serves, in a real browser and in headless Chromium: the
# report script of the page carries out the orders and answers each with a report. Each class that extends this one
# gives the orders of one service.
class OrderedPageAccess:
    # Gives the orders, reads the answers from the reports and waits on the clock.
    def __init__(self, orders: OrderGiver, reports: PageReports, clock: Clock) -> None:
        self._orders = orders
        self._reports = reports
        self._clock = clock

    # Waits for the report of the kind that answers the present order, which has the number, takes the order back and
    # returns the report. Runs check before each look. Fails the step without an answer in ORDER_SECONDS, and shows the
    # errors of the page then. They fail no step at once unless check does so, because a case can expect an error.
    def _wait_for_answer(self, step: str, number: int, kind: ReportKind,
        check: Callable[[], None] = lambda: None) -> PageReport:
        # The answers to the order, none before the page carried it out.
        def answers() -> list[PageReport]:
            return [report for report in self._reports.all() if (report.kind, report.order) == (kind, number)]

        try:
            answer, *_ = wait_until(self._clock, step, "the page's answer to the order", answers, bool, ORDER_SECONDS,
                check)
        except StepFailure:
            self._check_errors(step)
            raise
        finally:
            self._orders.withdraw()

        return answer

    # Fails the step when the page reported an error.
    def _check_errors(self, step: str) -> None:
        errors = self._reports.errors()

        if errors:
            raise StepFailure(step, "no error of the page", " | ".join(errors))
