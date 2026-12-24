from browsers.browser_app import START_LIMIT_SECONDS
from browsers.page_report import PageReport
from browsers.page_reports import PageReports
from browsers.report_kind import ReportKind
from cases.shortcut import Chord, chord_text
from driver.role import Role
from driver.session import Session


# The loads of the app's page in a browser since the start of the app, as the page reported them.
class PageLoads:
    # Reads the loads from the reports.
    def __init__(self, reports: PageReports) -> None:
        self._reports = reports

    # The loads in words, oldest first.
    def __str__(self) -> str:
        return "; ".join(map(str, self._starts()))

    # Presses the keys, with which the browser loads the page again, in the started app, and requires one more load that
    # is cross-origin isolated and the text box of the app. The app has started once its .NET has loaded too. In Firefox
    # a press before that can leave .NET with an AbortError in the page that goes away.
    def reload(self, session: Session, keys: Chord) -> None:
        session.waits.wait_until("load .NET", "a page whose .NET has loaded",
            lambda: any(report.kind == ReportKind.DOTNET_LOADED for report in self._reports.all()),
            lambda loaded: loaded, START_LIMIT_SECONDS)
        before = self._isolated_loads()
        session.actions.press_keys(*keys)
        session.waits.wait_until(f"press {chord_text(keys)}",
            f"{before + 1} loads that are cross-origin isolated, and a text box",
            lambda: (self._isolated_loads(), _shows_text_box(session)), lambda state: state == (before + 1, True),
            START_LIMIT_SECONDS)

    # The report of each load, oldest first.
    def _starts(self) -> list[PageReport]:
        return [report for report in self._reports.all() if report.kind == ReportKind.STARTED]

    # How many of the loads are cross-origin isolated.
    def _isolated_loads(self) -> int:
        return sum(report.isolated for report in self._starts())


# Whether the page shows a text box.
def _shows_text_box(session: Session) -> bool:
    return any(control.role == Role.TEXT_BOX for control in session.read_controls().walk())
