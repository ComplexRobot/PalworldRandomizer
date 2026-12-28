from pathlib import Path

from browsers.file_buttons import find_button
from browsers.start_limits import STEP_SECONDS
from cases.drag_kind import DragKind
from cases.foreign_drag import ForeignDrag
from cases.locators import Locators
from desktop.setup_texts import CHOOSE
from driver.rectangle import Rectangle
from driver.session import Session


# Drops the file on its box, at the button that opens the dialog for it, and waits until the box holds the file. The
# user drags the file out of a window over a lower corner of the area.
def drop_file(session: Session, drag: ForeignDrag, file: Path, area: Rectangle) -> None:
    button = find_button(session, f"{CHOOSE} {file.name}")
    drag.drop(DragKind.ADDRESS, file.as_uri(), area, button.bounds.center)
    session.waits.wait_until(f"drop {file.name} on its box", f"the box with {file.name}",
        lambda: Locators(session.read_controls()).text_box(file.name).value, lambda value: value == file.name,
        STEP_SECONDS)
