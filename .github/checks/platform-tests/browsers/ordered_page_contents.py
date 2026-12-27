from browsers.page_orders import PageOrders
from browsers.page_report import PageReport
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from cases.contents_state import ContentsState
from cases.page_contents import PageContents
from driver.clock import Clock
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until

# The most real seconds that the page may take to carry out an order.
ORDER_SECONDS = 10.0


# Brings contents into a page that the test server of reporting_server serves, in a real browser and in headless
# Chromium: the report script of the page carries out the orders and answers each with a report.
class OrderedPageContents(PageContents):
    # Gives the orders, reads the answers from the reports and waits on the clock.
    def __init__(self, orders: PageOrders, reports: PageReports, clock: Clock) -> None:
        self._orders = orders
        self._reports = reports
        self._clock = clock

    # PageContents: fails the step when the selector gives no element that shows or more than one.
    def put(self, selector: str, name: str, grows: bool = False) -> ContentsState:
        return self._carry_out(f"put the contents {name!r} into {selector}", name, selector, grows)

    # PageContents: fails the step when the page holds no contents of the name.
    def read(self, name: str) -> ContentsState:
        return self._carry_out(f"read the contents {name!r}", name, None)

    # Gives the order and waits for its answer. Fails the step when the page reports an error or gives no answer in
    # ORDER_SECONDS.
    def _carry_out(self, step: str, name: str, selector: str | None, grows: bool = False) -> ContentsState:
        # Fails the step when the page reported an error.
        def check() -> None:
            errors = self._reports.errors()

            if errors:
                raise StepFailure(step, "no error of the page", " | ".join(errors))

        number = self._orders.give(name, selector, grows)

        try:
            answers = wait_until(self._clock, step, "the page's answer to the order", lambda: self._answers(number),
                bool, ORDER_SECONDS, check)
        finally:
            self._orders.withdraw()

        answer = answers[0]
        return ContentsState(answer.shown, answer.text, answer.selected, answer.right, answer.down, answer.focused)

    # The reports that answer the order of the number, none before the page carried it out.
    def _answers(self, number: int) -> list[PageReport]:
        return [report for report in self._reports.all()
            if report.kind == ReportKind.CONTENTS and report.order == number]
