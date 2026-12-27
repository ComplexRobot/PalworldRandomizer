from __future__ import annotations

from dataclasses import dataclass, field

from driver.rectangle import Rectangle

# The red, the green and the blue of one pixel, for each of which a picture holds one byte.
type Color = tuple[int, int, int]
COLOR_BYTES = 3


# The place of the first byte of an area's row in the content of a picture whose area holds it. The row counts from the
# top of the picture.
def row_start(picture: Rectangle, area: Rectangle, row: int) -> int:
    return (row * int(picture.width) + int(area.left - picture.left)) * COLOR_BYTES


# A picture of an area of the screen whose sides are whole pixels. The content holds the colors of the pixels, row by
# row from the top.
@dataclass(frozen=True)
class Picture:
    area: Rectangle
    content: bytes = field(repr=False)

    # How many pixels one row has.
    @property
    def width(self) -> int:
        return int(self.area.width)

    # The color of each pixel, row by row from the top.
    def colors(self) -> tuple[Color, ...]:
        return tuple(zip(*(self.content[part::COLOR_BYTES] for part in range(COLOR_BYTES)), strict=True))

    # The part of the picture that shows the area, which lies inside that of the picture.
    def cut(self, area: Rectangle) -> Picture:
        first_row = int(area.top - self.area.top)
        starts = (row_start(self.area, area, row) for row in range(first_row, first_row + int(area.height)))
        return Picture(area, b"".join(self.content[start:start + int(area.width) * COLOR_BYTES] for start in starts))
