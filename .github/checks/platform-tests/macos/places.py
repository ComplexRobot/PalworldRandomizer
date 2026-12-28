from collections.abc import Mapping

from driver.rectangle import Rectangle
from macos.accessibility_attributes import POSITION, SIZE

# The area of an element or window whose place the system does not give.
NO_AREA = Rectangle(0, 0, 0, 0)


# The area of a window by the dictionary that the window server gives for its bounds, NO_AREA when it is missing.
def window_area(bounds: object) -> Rectangle:
    if not isinstance(bounds, dict):
        return NO_AREA

    return Rectangle(bounds["X"], bounds["Y"], bounds["Width"], bounds["Height"])


# The area of the element with the attribute values, NO_AREA when the system gives no place or no size.
def area_of(values: Mapping[str, object]) -> Rectangle:
    position = values.get(POSITION)
    size = values.get(SIZE)

    if not isinstance(position, tuple) or not isinstance(size, tuple):
        return NO_AREA

    return Rectangle(position[0], position[1], size[0], size[1])
