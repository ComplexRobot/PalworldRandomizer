from dataclasses import dataclass

from cases.geometry import point_in
from driver.picture import Color, Picture
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure

# How far left of the button of a box the picture of its side starts and ends. The border of the box lies between them,
# and the start lies where the glow fades out.
REACH = 20
CLEAR = 2

# How far outside the border the glow is read, past the dashed line around the box and well inside the glow.
GLOW_DISTANCE = 4

# The least difference of a red, a green or a blue that counts as another color. The border differs from the inside of a
# box under a drag by 13 and more, the glow from the page by 20 and more there, and the gaps of the dashed line from its
# dashes by 60 and more.
CONTRAST = 5


# The marks that a user sees at the box of a game file on Setup: the glow of a file that the app needs, and the dashed
# line around a box that takes the file which the user holds over it.
@dataclass(frozen=True)
class BoxMarks:
    glows: bool
    is_dashed: bool


# The area of the screen from which read_marks reads the marks of a box, at the left side of the box beside its first
# button. The accessibility interface lists neither the box nor its marks.
def side_of_box(button: Rectangle) -> Rectangle:
    return Rectangle(button.left - REACH, button.top, REACH - CLEAR, button.height)


# The points of the areas that a window from which a user drags covers when it covers any part of them, because it lies
# at the bottom of the app window.
def lower_ends(areas: list[Rectangle]) -> frozenset[Point]:
    return frozenset(point_in(area, across, 1) for area in areas for across in (0, 1))


# The marks of the box whose side the picture shows. Compares colors of the picture alone, because a Mac shows each
# color as its screen needs it. Fails the step when the picture shows no border.
def read_marks(step: str, side: Picture) -> BoxMarks:
    colors = side.colors()
    columns = [colors[start::side.width] for start in reversed(range(side.width))]
    inside = columns[0][0]
    border = next((place for place, column in enumerate(columns) if _differs(column, inside)), None)

    if border is None or border + GLOW_DISTANCE >= len(columns):
        raise StepFailure(step, "the border of a box", f"none in {side.area}")

    line, glow, page = columns[border + 1], columns[border + GLOW_DISTANCE], columns[-1]
    return BoxMarks(_differs(glow, page[0]), _differs(line, line[0]))


# Whether any of the colors is another one than the given color.
def _differs(colors: tuple[Color, ...], other: Color) -> bool:
    return any(abs(part - other_part) >= CONTRAST for color in colors
        for part, other_part in zip(color, other, strict=True))
