from collections.abc import Sequence
from itertools import groupby

from browsers.page_report import PageReport
from browsers.report_kind import ReportKind


# The numbers of the reports that arrived from each load of the page, oldest first, and those of the lost ones between
# them. The page numbers the reports of a load from 1 up. The report on the icons takes no part in that.
def report_numbers(reports: Sequence[PageReport]) -> str:
    numbered = [report for report in reports if report.kind != ReportKind.ICONS]
    loads = [[report.sequence for report in load] for _, load in groupby(numbered, lambda report: report.load)]
    return "\n".join(f"load {place}: {_numbers_of(numbers)}" for place, numbers in enumerate(loads, 1))


# The count of the numbers, the last one and those that are missing before it.
def _numbers_of(numbers: Sequence[int]) -> str:
    missing = sorted(set(range(1, max(numbers))) - set(numbers))
    lost = f"without {', '.join(map(str, missing))}" if missing else "without a gap"
    return f"{len(numbers)} reports with numbers up to {max(numbers)}, {lost}"
