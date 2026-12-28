# Contract tests of the reading of the marks of a game file's box from a picture, on pictures that the tests draw.
import unittest

from cases.box_marks import BoxMarks, read_marks, side_of_box
from driver.picture import Color, Picture
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure

STEP = "look at the box"

# The button of the box, whose left side the pictures show.
BUTTON = Rectangle(373, 301, 112, 28)

# The colors of the page, of the inside of a box under a drag, and of the border of a box that glows or not.
PAGE = (22, 25, 29)
SURFACE = (39, 56, 73)
LINE = (52, 60, 70)
ACCENT = (134, 180, 223)

# The glow in the pixels outside the border, from the nearest one, as the browsers draw it.
GLOW = ((74, 97, 119), (67, 87, 106), (60, 77, 94), (53, 68, 82), (47, 59, 70), (42, 51, 61), (37, 45, 53),
    (33, 39, 46), (30, 35, 41), (27, 32, 37))

# The width of the space between the border and the button, that of the dashed line, and the length of a dash.
SPACE = 8
OUTLINE = 2
DASH = 4


# The color of the pixel in the row at the distance left of the button, for a box with the marks. A solid line stands in
# the place of the dashed one when is_solid is set.
def color_at(row: int, distance: int, marks: BoxMarks, is_solid: bool) -> Color:
    outside = distance - SPACE - 2

    if outside < -1:
        return SURFACE if marks.is_dashed else PAGE

    if outside == -1:
        return ACCENT if marks.glows else LINE

    if outside < OUTLINE and (is_solid or marks.is_dashed and row // DASH % 2 == 0):
        return ACCENT

    return GLOW[outside] if marks.glows and outside < len(GLOW) else PAGE


# A picture of the side of a box with the marks.
def picture_of(marks: BoxMarks, is_solid: bool = False) -> Picture:
    area = side_of_box(BUTTON)
    colors = [color_at(row, int(BUTTON.left - area.left) - column, marks, is_solid) for row in range(int(area.height))
        for column in range(int(area.width))]
    return Picture(area, bytes(part for color in colors for part in color))


# The marks of a box.
class BoxMarksTests(unittest.TestCase):
    # The picture tells each of the two marks alone, both and none.
    def test_a_picture_tells_the_marks(self) -> None:
        for marks in (BoxMarks(glows, is_dashed) for glows in (False, True) for is_dashed in (False, True)):
            with self.subTest(marks=marks):
                self.assertEqual(marks, read_marks(STEP, picture_of(marks)))

    # A solid line around the box is not the mark of a drag.
    def test_a_solid_line_is_no_dashed_one(self) -> None:
        for glows in (False, True):
            with self.subTest(glows=glows):
                marks = BoxMarks(glows, False)
                self.assertEqual(marks, read_marks(STEP, picture_of(marks, is_solid=True)))

    # A fault: the picture shows no box, as one of a page that the browser did not draw. The step fails.
    def test_a_picture_without_a_box_fails_the_step(self) -> None:
        area = side_of_box(BUTTON)
        empty = Picture(area, bytes(PAGE) * int(area.width) * int(area.height))

        with self.assertRaisesRegex(StepFailure, "look at the box: expected the border of a box; last observed none"):
            read_marks(STEP, empty)
