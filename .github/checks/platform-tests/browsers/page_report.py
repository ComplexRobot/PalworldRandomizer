from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, fields

from browsers.report_kind import ReportKind
from cases.contents_state import ContentsState
from cases.control_state import ControlState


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
    # The text of the error, or the state of the page in words.
    text: str = ""
    # The name under which the app keeps the game file, such as Archive.
    name: str = ""
    # Whether the page that started is cross-origin isolated.
    isolated: bool = False
    # The number of the order that the report answers.
    order: int = 0
    # The state of the contents of the tests, or None in a report of another kind than CONTENTS.
    contents: ContentsState | None = None
    # The state of a control of the app, or None in a report of another kind than CONTROL.
    control: ControlState | None = None
    # The names of the icons in the database of the page.
    names: Sequence[str] = ()

    # The report's place in the order in which the page sent its reports.
    @property
    def position(self) -> tuple[float, int]:
        return self.load, self.sequence

    # The report in words, such as "KeyT down as press 2" or "press 2 canceled".
    def __str__(self) -> str:
        return FORMATS[self.kind].words(self)


# What a report of one kind holds: its fields, each with the types it may have, the call that puts it into words, and
# the name and the class of its member with a state, or None for a kind without one.
@dataclass(frozen=True)
class _Format:
    fields: Mapping[str, tuple[type, ...]]
    words: Callable[[PageReport], str]
    state: tuple[str, type[ContentsState | ControlState]] | None = None


# The start of the words of a report that answers an order.
def _answered(report: PageReport) -> str:
    return f"order {report.order} answered"


# The answer to an order about contents in words.
def _contents_words(report: PageReport) -> str:
    state = report.contents
    return (f"{_answered(report)}: {'shown' if state.shown else 'hidden'}, text {state.text!r}, "
        f"selected {state.selected!r}, scrolled to {state.right},{state.down}, focus on {state.focused!r}")


# The answer to an order about a control in words.
def _control_words(report: PageReport) -> str:
    return f"{_answered(report)}: {report.control}"


# The format of each kind of report, and the fields that every report holds.
FORMATS: Mapping[ReportKind, _Format] = {
    ReportKind.STARTED: _Format({"Isolated": (bool,)},
        lambda report: "page loaded, isolated" if report.isolated else "page loaded"),
    ReportKind.KEY_DOWN: _Format({"Press": (int,), "Code": (str,)},
        lambda report: f"{report.code} down as press {report.press}"),
    ReportKind.KEY_DECIDED: _Format({"Press": (int,), "Canceled": (bool,)},
        lambda report: f"press {report.press} {'canceled' if report.canceled else 'left to the browser'}"),
    ReportKind.KEY_UP: _Format({"Code": (str,)}, lambda report: f"{report.code} up"),
    ReportKind.FOCUS_GAINED: _Format({}, lambda _: "focus gained"),
    ReportKind.FOCUS_LOST: _Format({}, lambda _: "focus lost"),
    ReportKind.DOTNET_LOADED: _Format({}, lambda _: ".NET loaded"),
    ReportKind.FILE_KEPT: _Format({"Name": (str,)}, lambda report: f"{report.name} saved for the next visit"),
    ReportKind.ERROR: _Format({"Text": (str,)}, lambda report: f"error: {report.text}"),
    ReportKind.CONTENTS: _Format({"Order": (int,), "Shown": (bool,), "Text": (str,), "Selected": (str,),
        "Right": (int, float), "Down": (int, float), "Focused": (str,)}, _contents_words,
        ("contents", ContentsState)),
    ReportKind.ICONS: _Format({"Names": (list,)}, lambda report: f"icons in the database: {report.names}"),
    ReportKind.STATE: _Format({"Order": (int,), "Text": (str,)},
        lambda report: f"{_answered(report)} with the state of the page"),
    ReportKind.CONTROL: _Format({"Order": (int,), "Count": (int,), "Value": (str,), "Selected": (str,),
        "Disabled": (bool,), "Focused": (bool,), "Reachable": (bool,), "Left": (int, float), "Top": (int, float),
        "Width": (int, float), "Height": (int, float), "PageWidth": (int, float)}, _control_words,
        ("control", ControlState)),
    ReportKind.SAVED: _Format({"Order": (int,)}, lambda report: f"{_answered(report)}: text saved"),
}
SHARED_FIELDS: Mapping[str, tuple[type, ...]] = {"Load": (int, float), "Sequence": (int,), "Kind": (str,)}


# Reads the text of a message of the report script. Fails with ValueError unless it is a JSON object with exactly the
# fields of its kind, each of its type.
def parse_report(message: str) -> PageReport:
    value = json.loads(message)

    if not isinstance(value, dict):
        raise ValueError("the message is no JSON object")

    kind = ReportKind(value.get("Kind"))
    types_by_name = {**SHARED_FIELDS, **FORMATS[kind].fields}

    if value.keys() != types_by_name.keys() \
        or any(type(value[name]) not in types for name, types in types_by_name.items()):
        raise ValueError(f"the message does not hold the fields {', '.join(types_by_name)} with their types")

    members = {name.lower(): value[name] for name in types_by_name} | {"kind": kind}
    state = FORMATS[kind].state

    if state is not None:
        name, state_type = state
        members[name] = state_type(**{field.name: members.pop(field.name.replace("_", ""))
            for field in fields(state_type)})

    return PageReport(**members)
