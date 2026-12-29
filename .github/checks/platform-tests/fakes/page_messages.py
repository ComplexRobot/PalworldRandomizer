import itertools
import json

from browsers.report_kind import ReportKind

# The time of a load that comes after one of the default time.
LATER_LOAD = 2.5


# Writes the messages that the report script sends in one load of a page, numbered from 1 up.
class PageMessages:
    # Starts the load.
    def __init__(self, load: float = 1.5) -> None:
        self._load = load
        self._sequence = itertools.count(1)

    # The text of the next message, a report of the kind with the fields.
    def next(self, kind: ReportKind, **fields: object) -> str:
        return json.dumps({"Load": self._load, "Sequence": next(self._sequence), "Kind": kind.value, **fields})
