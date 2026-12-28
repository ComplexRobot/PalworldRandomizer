from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from driver.rectangle import Rectangle
from driver.role import Role

OUTLINE_INDENT = "    "


# A live control of the app as the system's accessibility interface reports it at one moment, with the controls it holds
# in their order. Value is the text that a text box holds or the name of the choice that a dropdown shows, empty for
# other controls. Caret is the caret's place in the text of a text box, None for other controls. Expanded is whether the
# list of a dropdown is open, None for other controls and where the driver does not know it. A dropdown holds no
# controls, because its choices show only while it is open and the systems list them in different ways.
# The value of a number box is its number, and a switch is selected while it is on.
@dataclass(frozen=True)
class Control:
    role: Role
    name: str
    bounds: Rectangle
    value: str = ""
    caret: int | None = None
    focused: bool = False
    selected: bool = False
    expanded: bool | None = None
    children: tuple[Control, ...] = ()

    # Yields this control, then the controls it holds, depth first in their order.
    def walk(self) -> Iterator[Control]:
        yield self

        for child in self.children:
            yield from child.walk()

    # Yields one line for this control and for each control it holds, depth first, indented by depth.
    def outline(self, depth: int) -> Iterator[str]:
        caret = "" if self.caret is None else f" caret {self.caret}"
        states = "".join(state for state, held in ((" focused", self.focused), (" selected", self.selected),
            (" expanded", self.expanded)) if held)
        yield (f"{OUTLINE_INDENT * depth}{self.role.value} {self.name!r} value {self.value!r}{caret}{states} at "
            f"{self.bounds.left},{self.bounds.top} size {self.bounds.width}x{self.bounds.height}")

        for child in self.children:
            yield from child.outline(depth + 1)
