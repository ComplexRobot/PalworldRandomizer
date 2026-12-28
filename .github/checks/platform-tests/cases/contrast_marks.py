# The lines that a contrast theme draws in place of the glow of a box and of the ring of the New tab button. A shadow
# does not show in such a theme.
from collections.abc import Sequence

from cases.locators import Locators
from driver.control import Control
from driver.picture import Color
from driver.rectangle import Rectangle
from driver.screen_picture import take_picture
from driver.session import Session

# How much of each line shows, from 0 to 1: the outlines of the boxes of the archive and of the mapping file, and the
# border of the New tab button. First while the app needs both files, then once their data is loaded.
FILES_NEEDED = (1, 1, 0)
NEW_TAB_NEXT = (0, 0, 1)

# How far left of the first button in a box its outline lies at most, and how far into the New tab button its border
# reaches at most.
OUTLINE_REACH = 16
BORDER_REACH = 4


# Waits until the lines show as the marks tell, in the color, on the screen. The buttons are the names of the first one
# in each box.
def wait_for_marks(session: Session, step: str, buttons: Sequence[str], color: Color, marks: tuple[float, ...],
    limit_seconds: float) -> None:
    session.waits.wait_until(step, f"the parts {marks} of the outlines of both boxes and of the border of the New tab "
        f"button in the color {color}", lambda: _read_marks(session.read_controls(), buttons, color),
        lambda found: found == marks, limit_seconds)


# How much of each line shows in the color.
def _read_marks(page: Control, buttons: Sequence[str], color: Color) -> tuple[float, ...]:
    locators = Locators(page)
    places = [locators.button(name).bounds for name in buttons]
    plus = locators.strip().plus.bounds
    areas = [Rectangle(place.left - OUTLINE_REACH, place.top, OUTLINE_REACH, place.height) for place in places]
    # The corners of the button are round, so only the middle half of its left side counts.
    border = Rectangle(plus.left, plus.top + plus.height / 4, BORDER_REACH, plus.height / 2)
    return tuple(_line_part(area, color) for area in (*areas, border))


# The part of the rows of pixels in the area that a line in the color crosses.
def _line_part(area: Rectangle, color: Color) -> float:
    picture = take_picture(area)
    colors = picture.colors()
    rows = [colors[start:start + picture.width] for start in range(0, len(colors), picture.width)]
    return sum(color in row for row in rows) / len(rows)
