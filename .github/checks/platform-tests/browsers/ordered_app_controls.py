from browsers.ordered_page_access import OrderedPageAccess
from browsers.report_kind import ReportKind
from cases.app_controls import AppControls
from cases.control_state import ControlState


# Reads the controls of a page by orders.
class OrderedAppControls(OrderedPageAccess, AppControls):
    # AppControls: the state in the answer of the page.
    def read(self, name: str) -> ControlState:
        return self._wait_for_answer(f"read the control {name!r}", self._orders.order_control(name),
            ReportKind.CONTROL).control
