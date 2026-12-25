import threading

from browsers.page_report import PageReport, parse_report
from browsers.report_kind import ReportKind


# The reports of the page since the app's start, which the threads of the test server add and the cases read.
class PageReports:
    # Holds no report.
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._reports: list[PageReport] = []
        self._refused: list[str] = []

    # Forgets every report, for a new start of the app.
    def clear(self) -> None:
        with self._lock:
            self._reports.clear()
            self._refused.clear()

    # Adds the report of the message. A message that is no report counts as an error of the page, and fails with
    # ValueError.
    def receive(self, message: str) -> None:
        try:
            report = parse_report(message)
        except ValueError as error:
            with self._lock:
                self._refused.append(f"the page sent a message that is no report, {error}: {message}")

            raise

        with self._lock:
            self._reports.append(report)

    # Every report in the order in which the page sent them, whatever the order they arrived in.
    def all(self) -> tuple[PageReport, ...]:
        with self._lock:
            return tuple(sorted(self._reports, key=lambda report: report.position))

    # The report of each load of the page, oldest first.
    def starts(self) -> tuple[PageReport, ...]:
        return tuple(report for report in self.all() if report.kind == ReportKind.STARTED)

    # The errors that the page reported, oldest first, then the messages that are no reports.
    def errors(self) -> tuple[str, ...]:
        reported = tuple(report.text for report in self.all() if report.kind == ReportKind.ERROR)

        with self._lock:
            return reported + tuple(self._refused)
