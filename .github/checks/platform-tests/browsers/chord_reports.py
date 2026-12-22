from itertools import pairwise

from browsers.key_codes import key_codes
from browsers.page_report import PageReport
from browsers.report_kind import ReportKind
from cases.shortcut import Chord


# What the page reported of one press of a chord: the reports from the keydown of the chord's first key on, so that a
# late report of an earlier key does not count.
class ChordReports:
    # Reads the reports that the page sent since the moment before the press.
    def __init__(self, chord: Chord, reports: tuple[PageReport, ...]) -> None:
        self._all = reports
        self._first_codes = key_codes(chord[0])
        start = next((index for index, report in enumerate(reports)
            if report.kind == ReportKind.KEY_DOWN and report.code in self._first_codes), len(reports))
        self._reports = reports[start:]
        self._press = next((report.press for report in self._reports
            if report.kind == ReportKind.KEY_DOWN and report.code in key_codes(chord[-1])), None)
        self._decisions = {report.press: report.canceled for report in self._reports
            if report.kind == ReportKind.KEY_DECIDED}

    # Whether the page reported the chord to its end with no report missing in between: until the page lost the focus,
    # or until the first key, which is released last, came up and the page had decided about every keydown.
    @property
    def complete(self) -> bool:
        whole = all(later.load == earlier.load and later.sequence == earlier.sequence + 1
            for earlier, later in pairwise(self._reports))
        released = any(report.kind == ReportKind.KEY_UP and report.code in self._first_codes
            for report in self._reports)
        decided = all(report.press in self._decisions for report in self._reports
            if report.kind == ReportKind.KEY_DOWN)
        return whole and (self.focus_lost or (released and decided))

    # Whether the keydown of the chord's last key reached the page.
    @property
    def received(self) -> bool:
        return self._press is not None

    # Whether the page canceled the keydown of the chord's last key.
    @property
    def canceled(self) -> bool:
        return self._press is not None and self._decisions.get(self._press, False)

    # Whether the page lost the focus at any time since the chord's first key went down.
    @property
    def focus_lost(self) -> bool:
        return any(report.kind == ReportKind.FOCUS_LOST for report in self._reports)

    # Whether the page has the focus after the last report.
    @property
    def focused(self) -> bool:
        changes = [report.kind for report in self._reports
            if report.kind in (ReportKind.FOCUS_GAINED, ReportKind.FOCUS_LOST)]
        return not changes or changes[-1] == ReportKind.FOCUS_GAINED

    # Every report since the moment before the press, in words.
    def __repr__(self) -> str:
        return f"the page reported {', '.join(map(str, self._all)) or 'nothing'}"
