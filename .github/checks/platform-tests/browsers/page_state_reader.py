from collections.abc import Callable
from dataclasses import replace

from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from driver.clock import Clock
from driver.page_account import PageAccount
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until

# The most real seconds that the page may take to tell its state. It counts its frames for one second, and in a hidden
# page the browser runs a timer only once a second.
STATE_SECONDS = 6.0


# Asks the page after a failure what it itself knows: whether the browser draws it, whether it got the release of the
# mouse and what it shows. The list of controls comes from the browser and can differ from that.
class PageStateReader:
    # Gives the orders, reads the answers from the reports and waits on the clock. Describe_screen tells the state of
    # the screen, or is None when the driver does not know it.
    def __init__(self, orders: PageOrders, reports: PageReports, clock: Clock,
        describe_screen: Callable[[], str] | None) -> None:
        self._orders = orders
        self._reports = reports
        self._clock = clock
        self._describe_screen = describe_screen

    # The state of the screen, where the driver knows it, and that of the page in words.
    def read(self) -> PageAccount:
        screen = "" if self._describe_screen is None else f"{self._describe_screen()}\n"
        page = self._page_account()
        return replace(page, text=screen + page.text)

    # What the page tells of itself, or that its script does not run.
    def _page_account(self) -> PageAccount:
        if not self._reports.starts():
            return PageAccount("The report script never started in the page.", False)

        begun = self._clock.now()
        number = self._orders.give(None, None)

        try:
            answers = wait_until(self._clock, "read the state of the page", "the page's answer",
                lambda: self._answers(number), bool, STATE_SECONDS)
        except StepFailure:
            return PageAccount(f"The script of the page does not run: it gave no answer in {STATE_SECONDS} seconds.",
                False)
        finally:
            self._orders.withdraw()

        seconds = self._clock.now() - begun
        text = f"The script of the page runs: it answered after {seconds:.1f} seconds.\n{answers[-1]}"
        return PageAccount(text, True)

    # The texts of the reports that answer the order of the number.
    def _answers(self, number: int) -> list[str]:
        return [report.text for report in self._reports.all()
            if report.kind == ReportKind.STATE and report.order == number]
