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
