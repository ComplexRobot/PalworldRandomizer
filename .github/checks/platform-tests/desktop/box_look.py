from collections.abc import Mapping

from cases.box_marks import BoxMarks, lower_ends, read_marks, side_of_box
from cases.drag_look import NO_LOOK, DragLook
from drag_source import runs_mutter
from driver.control import Control
from driver.screen_picture import take_picture
from driver.session import Session

# The seconds for the boxes to show their marks. The window of a drag waits longer than that for the drop.
MARK_SECONDS = 5


# A look at the marks of the boxes of the game files, which waits until each box shows the expected ones. Both mappings
# have the names of the files, and buttons holds the first button of each box at its place now. No look under Mutter,
# which lets no program take a picture of the screen through X.
def box_look(session: Session, step: str, buttons: Mapping[str, Control],
    expected: Mapping[str, BoxMarks]) -> DragLook:
    if runs_mutter():
        return NO_LOOK

    sides = {name: side_of_box(button.bounds) for name, button in buttons.items()}
    return DragLook(lower_ends(list(sides.values())), lambda: session.waits.wait_until(step,
        f"the boxes with the marks {expected}",
        lambda: {name: read_marks(step, take_picture(side)) for name, side in sides.items()},
        lambda marks: marks == expected, MARK_SECONDS))
