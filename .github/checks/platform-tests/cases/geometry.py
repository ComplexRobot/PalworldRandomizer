from driver.point import Point
from driver.rectangle import Rectangle


# The right edge of the area.
def right(area: Rectangle) -> float:
    return area.left + area.width


# The bottom edge of the area.
def bottom(area: Rectangle) -> float:
    return area.top + area.height


# Whether the two areas share any point inside both, edges that only touch left out.
def overlaps(first: Rectangle, second: Rectangle) -> bool:
    return (first.left < right(second) and second.left < right(first) and first.top < bottom(second)
        and second.top < bottom(first))


# Whether the point lies on the area, its left and top edges included and its right and bottom edges left out.
def contains(area: Rectangle, point: Point) -> bool:
    return area.left <= point.left < right(area) and area.top <= point.top < bottom(area)


# The point at the fractions of the area's width and height from its top left corner.
def point_in(area: Rectangle, across: float, down: float) -> Point:
    return Point(area.left + area.width * across, area.top + area.height * down)
