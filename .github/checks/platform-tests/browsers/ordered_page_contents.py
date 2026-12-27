from browsers.order_giver import OrderGiver
from browsers.page_reports import PageReports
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
    def __init__(self, orders: OrderGiver, reports: PageReports, clock: Clock) -> None:
        self._orders = orders
        self._reports = reports
        self._clock = clock

    # PageContents: fails the step when the selector gives no element that shows or more than one.
    def put(self, selector: str, name: str, grows: bool = False) -> None:
        self._wait_for_answer(f"put the contents {name!r} into {selector}",
            self._orders.order_put(name, selector, grows))

    # PageContents: fails the step when the page holds no contents of the name.
    def read(self, name: str) -> ContentsState:
        return self._wait_for_answer(f"read the contents {name!r}", self._orders.order_read(name))

    # Waits for the answer to the present order, which has the number, takes the order back and returns the state in the
    # answer. Fails the step when the page reports an error or gives no answer in ORDER_SECONDS.
    def _wait_for_answer(self, step: str, number: int) -> ContentsState:
        # Fails the step when the page reported an error.
        def check() -> None:
            errors = self._reports.errors()

            if errors:
                raise StepFailure(step, "no error of the page", " | ".join(errors))

        try:
            states = wait_until(self._clock, step, "the page's answer to the order", lambda: self._answers(number),
                bool, ORDER_SECONDS, check)
        finally:
            self._orders.withdraw()

        return states[0]

    # The states in the reports that answer the order of the number, none before the page carried it out.
    def _answers(self, number: int) -> list[ContentsState]:
        return [report.contents for report in self._reports.all()
            if report.contents is not None and report.order == number]
