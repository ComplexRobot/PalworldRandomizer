from collections import Counter
from dataclasses import replace

from cases.geometry import grown, intersection
from driver.picture import COLOR_BYTES, Color, Picture
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure

# What a picture has to show: the message of a warning is a box of one color with a border, and the distance of its text
# from the border tells that neither the box nor the window cuts the text off.
WHOLE_MESSAGE = "a box with a border on each side and a text that touches none of them"

# How far from the ends of a side its round corners reach, and how far inside the border the box holds no text.
CORNER = 8
MARGIN = 4

# The width of the border.
BORDER = 1


# The area of the message on the screen, border included, that came up between the two pictures of one area. Fails the
# step when no message came up or when it does not show whole. No service of a system lists the message, whose text is
# the name of the button already, so a test has to look at the screen.
def read_message(step: str, before: Picture, after: Picture) -> Rectangle:
    if before.content == after.content:
        raise StepFailure(step, WHOLE_MESSAGE, "the window without a change")

    before, after = _changed_rows(before, after)
    old, new = before.colors(), after.colors()
    changed = [place for place, (then, now) in enumerate(zip(old, new, strict=True)) if then != now]
    background, _ = Counter(new[place] for place in changed).most_common(1)[0]
    rows, columns = zip(*(divmod(place, after.width) for place in changed if new[place] == background))
    box = Rectangle(min(columns), min(rows), max(columns) - min(columns) + 1, max(rows) - min(rows) + 1)
    message = grown(box, BORDER)
    seen_at = _on_screen(box, after)

    if min(message.left, message.top, after.area.width - message.left - message.width,
        after.area.height - message.top - message.height) < 0:
        raise StepFailure(step, WHOLE_MESSAGE, f"a box that the end of the window cuts off at {seen_at}")

    if not all(_is_line(old, new, side) for side in _sides(message, after.width)):
        raise StepFailure(step, WHOLE_MESSAGE, f"a box without a border on each side at {seen_at}")

    if any(new[place] != background for inset in range(MARGIN)
        for side in _sides(grown(box, -inset), after.width) for place in side):
        raise StepFailure(step, WHOLE_MESSAGE, f"a text that touches a side of the box at {seen_at}")

    if all(new[place] == background for place in _places(grown(box, -MARGIN), after.width)):
        raise StepFailure(step, WHOLE_MESSAGE, f"a box without a text at {seen_at}")

    return _on_screen(message, after)


# The two pictures of one area, which differ, without the rows above and below the change, so that a look at a whole
# window goes through few pixels. Keeps BORDER more rows on both sides of the change, where the area has them.
def _changed_rows(before: Picture, after: Picture) -> tuple[Picture, Picture]:
    size = after.width * COLOR_BYTES
    rows = [start // size for start in range(0, len(after.content), size)
        if before.content[start:start + size] != after.content[start:start + size]]
    changed = Rectangle(after.area.left, after.area.top + rows[0], after.area.width, rows[-1] - rows[0] + 1)
    kept = intersection(replace(changed, top=changed.top - BORDER, height=changed.height + 2 * BORDER), after.area)
    return before.cut(kept), after.cut(kept)


# The place on the screen of an area that is measured from the top left corner of the picture.
def _on_screen(area: Rectangle, picture: Picture) -> Rectangle:
    return replace(area, left=picture.area.left + area.left, top=picture.area.top + area.top)


# Whether the places hold a line of one color that was not there before.
def _is_line(old: tuple[Color, ...], new: tuple[Color, ...], places: list[int]) -> bool:
    return len({new[place] for place in places}) == 1 and any(old[place] != new[place] for place in places)


# The places of the outermost pixels of the box on each of its sides, without the corners, in a picture of the width.
def _sides(box: Rectangle, width: int) -> tuple[list[int], ...]:
    lying = Rectangle(box.left + CORNER, box.top, box.width - 2 * CORNER, 1)
    standing = Rectangle(box.left, box.top + CORNER, 1, box.height - 2 * CORNER)
    lower = replace(lying, top=box.top + box.height - 1)
    right = replace(standing, left=box.left + box.width - 1)
    return tuple(_places(side, width) for side in (lying, lower, standing, right))


# The places of the pixels of the box in a picture of the width.
def _places(box: Rectangle, width: int) -> list[int]:
    return [row * width + column for row in range(int(box.top), int(box.top + box.height))
        for column in range(int(box.left), int(box.left + box.width))]
