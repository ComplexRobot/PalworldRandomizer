from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from fakes.page_messages import PageMessages


# A page whose report script sends what a test tells it to, straight to the reports.
class ScriptedPage:
    # Starts one load of the page, which sent nothing yet.
    def __init__(self, reports: PageReports) -> None:
        self._reports = reports
        self._messages = PageMessages()

    # Sends the next report, one of the kind with the fields.
    def send(self, kind: ReportKind, **fields: object) -> None:
        self._reports.receive(self._messages.next(kind, **fields))

    # Counts the next report, one of the kind with the fields, but loses it on the way.
    def lose(self, kind: ReportKind, **fields: object) -> None:
        self._messages.next(kind, **fields)
