from driver.point import Point
from driver.rectangle import Rectangle


# The right edge of the area.
def right(area: Rectangle) -> float:
    return area.left + area.width


# The bottom edge of the area.
def bottom(area: Rectangle) -> float:
    return area.top + area.height


# The area with each side moved out by the distance, or in by a negative one.
def grown(area: Rectangle, distance: float) -> Rectangle:
    return Rectangle(area.left - distance, area.top - distance, area.width + 2 * distance, area.height + 2 * distance)


# The smallest area that holds both areas.
def union(first: Rectangle, second: Rectangle) -> Rectangle:
    left = min(first.left, second.left)
    top = min(first.top, second.top)
    return Rectangle(left, top, max(right(first), right(second)) - left, max(bottom(first), bottom(second)) - top)


# The area that both areas share, without a width or a height when they share none.
def intersection(first: Rectangle, second: Rectangle) -> Rectangle:
    left = max(first.left, second.left)
    top = max(first.top, second.top)
    return Rectangle(left, top, max(min(right(first), right(second)) - left, 0),
        max(min(bottom(first), bottom(second)) - top, 0))


# Whether the two areas share any point inside both, edges that only touch left out.
def overlaps(first: Rectangle, second: Rectangle) -> bool:
    return (first.left < right(second) and second.left < right(first) and first.top < bottom(second)
        and second.top < bottom(first))


# Whether the point lies on the area, its left and top edges included and its right and bottom edges left out.
def contains(area: Rectangle, point: Point) -> bool:
    return area.left <= point.left < right(area) and area.top <= point.top < bottom(area)


# Whether the inner area lies in the outer one, with no side further outside than the tolerance.
def lies_in(inner: Rectangle, outer: Rectangle, tolerance: float) -> bool:
    return (outer.left - inner.left <= tolerance and right(inner) - right(outer) <= tolerance
        and outer.top - inner.top <= tolerance and bottom(inner) - bottom(outer) <= tolerance)


# The point at the fractions of the area's width and height from its top left corner.
def point_in(area: Rectangle, across: float, down: float) -> Point:
    return Point(area.left + area.width * across, area.top + area.height * down)
