from browsers.ordered_page_access import OrderedPageAccess
from browsers.report_kind import ReportKind
from cases.page_storage import PageStorage


# Changes the storage of a page by orders.
class OrderedPageStorage(OrderedPageAccess, PageStorage):
    # PageStorage: returns once the page has saved the text.
    def save_text(self, name: str, text: str) -> None:
        self._wait_for_answer(f"save {text!r} in the entry {name!r}", self._orders.order_save(name, text),
            ReportKind.SAVED)
