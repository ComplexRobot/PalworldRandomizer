from browsers.ordered_page_access import OrderedPageAccess
from browsers.report_kind import ReportKind
from cases.contents_state import ContentsState
from cases.page_contents import PageContents


# Brings contents into a page by orders.
class OrderedPageContents(OrderedPageAccess, PageContents):
    # PageContents: fails the step when the selector gives no element that shows or more than one.
    def put(self, selector: str, name: str, grows: bool = False) -> None:
        self._wait_for_state(f"put the contents {name!r} into {selector}",
            self._orders.order_put(name, selector, grows))

    # PageContents: fails the step when the page holds no contents of the name.
    def read(self, name: str) -> ContentsState:
        return self._wait_for_state(f"read the contents {name!r}", self._orders.order_read(name))

    # The state in the answer to the present order, which has the number. Fails the step as soon as the page reports an
    # error.
    def _wait_for_state(self, step: str, number: int) -> ContentsState:
        return self._wait_for_answer(step, number, ReportKind.CONTENTS, lambda: self._check_errors(step)).contents
