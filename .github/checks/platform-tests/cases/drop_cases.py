import tempfile
from pathlib import Path

from cases.case import Case
from cases.case_context import CaseContext
from cases.drag_kind import DragKind
from cases.geometry import bottom
from cases.operating_system import OperatingSystem
from cases.search_cases import TYPED
from driver.point import Point

# The name of the case.
DROP_CASE_NAME = "A drop changes nothing but the text of a text box"

# What a user drops beside a file and the text TYPED: the address of a page on the internet.
LINK = "https://example.com/"

# How far above the bottom of the window a value is dropped on the page.
PAGE_INSET = 60


# A file, a link and a text that the user drops on the page change nothing, nor does a file on the search box. The
# search box takes a text, but not in the desktop app on Windows and macOS. There the host takes each drop, because it
# alone learns the paths of files, and the page gets none.
def drops_change_only_the_text_of_a_text_box(context: CaseContext) -> None:
    window = context.window().bounds
    page = Point(window.center.left, bottom(window) - PAGE_INSET)
    search_box = context.locators().search_box().bounds.center
    takes_text = not context.profile.is_desktop or context.profile.operating_system is OperatingSystem.LINUX

    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder).resolve() / "Dropped.html"
        file.write_text("<!DOCTYPE html><title>Dropped</title><p>Dropped</p>")
        _drop(context, "drop a file on the page", DragKind.ADDRESS, file.as_uri(), page, "")
        _drop(context, "drop a file on the search box", DragKind.ADDRESS, file.as_uri(), search_box, "")
        _drop(context, "drop a link on the page", DragKind.ADDRESS, LINK, page, "")
        _drop(context, "drop a text on the page", DragKind.TEXT, LINK, page, "")
        _drop(context, "drop a text on the search box", DragKind.TEXT, TYPED, search_box,
            TYPED if takes_text else "")


# Drops the value of the kind at the point, and requires one tab whose search box holds the text.
def _drop(context: CaseContext, step: str, kind: DragKind, value: str, end: Point, text: str) -> None:
    context.drop(step, kind, value, end)
    context.settle(step, f"one tab, its search box holding {text!r}", context.snapshot,
        lambda snapshot: (snapshot.selected_index, len(snapshot.kinds), snapshot.search_value) == (0, 2, text))


# The case of the drops, the same on every target.
DROP_CASES = (Case(DROP_CASE_NAME, drops_change_only_the_text_of_a_text_box),)
