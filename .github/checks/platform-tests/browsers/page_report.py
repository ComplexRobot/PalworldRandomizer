import json
from collections.abc import Sequence
from dataclasses import dataclass

from browsers.report_kind import ReportKind

# The fields that a report of each kind holds, and those that every report holds, each with the types it may have.
KIND_FIELDS: dict[ReportKind, dict[str, tuple[type, ...]]] = {
    ReportKind.STARTED: {"Isolated": (bool,)},
    ReportKind.KEY_DOWN: {"Press": (int,), "Code": (str,)},
    ReportKind.KEY_DECIDED: {"Press": (int,), "Canceled": (bool,)},
    ReportKind.KEY_UP: {"Code": (str,)},
    ReportKind.FOCUS_GAINED: {},
    ReportKind.FOCUS_LOST: {},
    ReportKind.DOTNET_LOADED: {},
    ReportKind.FILE_KEPT: {"Name": (str,)},
    ReportKind.ERROR: {"Text": (str,)},
    ReportKind.CONTENTS: {"Order": (int,), "Shown": (bool,), "Text": (str,), "Selected": (str,), "Right": (int, float),
        "Down": (int, float), "Focused": (str,)},
    ReportKind.ICONS: {"Names": (list,)},
    ReportKind.STATE: {"Order": (int,), "Text": (str,)},
}
SHARED_FIELDS: dict[str, tuple[type, ...]] = {"Load": (int, float), "Sequence": (int,), "Kind": (str,)}


# One report that the report script sent from the page. Load is the time the page was loaded, which orders the loads,
# and sequence numbers the reports of a load from 1 up.
@dataclass(frozen=True)
class PageReport:
    load: float
    sequence: int
    kind: ReportKind
    # The number of the keydown in its load, which its KEY_DOWN and its KEY_DECIDED share.
    press: int = 0
    # The code that the browser gives the key's place on the keyboard, such as KeyT.
    code: str = ""
    # Whether the page canceled the keydown.
    canceled: bool = False
    # The text of the error, the one in the text box of the contents or the state of the page in words.
    text: str = ""
    # The name under which the app keeps the game file, such as Archive.
    name: str = ""
    # Whether the page that started is cross-origin isolated.
    isolated: bool = False
    # The number of the order that the report answers, and the state of the contents as ContentsState has it.
    order: int = 0
    shown: bool = False
    selected: str = ""
    right: float = 0
    down: float = 0
    focused: str = ""
    # The names of the icons in the database of the page.
    names: Sequence[str] = ()

    # The report's place in the order in which the page sent its reports.
    @property
    def position(self) -> tuple[float, int]:
        return self.load, self.sequence

    # The report in words, such as "KeyT down as press 2" or "press 2 canceled".
    def __str__(self) -> str:
        match self.kind:
            case ReportKind.STARTED:
                return "page loaded, isolated" if self.isolated else "page loaded"
            case ReportKind.KEY_DOWN:
                return f"{self.code} down as press {self.press}"
            case ReportKind.KEY_DECIDED:
                return f"press {self.press} {'canceled' if self.canceled else 'left to the browser'}"
            case ReportKind.KEY_UP:
                return f"{self.code} up"
            case ReportKind.FOCUS_GAINED:
                return "focus gained"
            case ReportKind.FOCUS_LOST:
                return "focus lost"
            case ReportKind.DOTNET_LOADED:
                return ".NET loaded"
            case ReportKind.FILE_KEPT:
                return f"{self.name} saved for the next visit"
            case ReportKind.ERROR:
                return f"error: {self.text}"
            case ReportKind.CONTENTS:
                return (f"order {self.order} answered: {'shown' if self.shown else 'hidden'}, text {self.text!r}, "
                    f"selected {self.selected!r}, scrolled to {self.right},{self.down}, focus on {self.focused!r}")
            case ReportKind.ICONS:
                return f"icons in the database: {self.names}"
            case ReportKind.STATE:
                return f"order {self.order} answered with the state of the page"


# Reads the text of a message of the report script. Fails with ValueError unless it is a JSON object with exactly the
# fields of its kind, each of its type.
def parse_report(message: str) -> PageReport:
    value = json.loads(message)

    if not isinstance(value, dict):
        raise ValueError("the message is no JSON object")

    kind = ReportKind(value.get("Kind"))
    fields = SHARED_FIELDS | KIND_FIELDS[kind]

    if value.keys() != fields.keys() or any(type(value[name]) not in types for name, types in fields.items()):
        raise ValueError(f"the message does not hold the fields {', '.join(fields)} with their types")

    return PageReport(**{name.lower(): value[name] for name in fields} | {"kind": kind})
