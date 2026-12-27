from case_fakes.fault import Fault
from case_fakes.simulated_panel import SimulatedPanel
from driver.rectangle import Rectangle


# The place of the panel of an open page of the simulated app: whether it stands at the right side of the page, and
# whether the user drags its header.
class SimulatedPanelMove:
    # Starts at the left side, with no drag.
    def __init__(self) -> None:
        self.is_right = False
        self._held = False

    # The area as wide as the page whose left edge is that of the panel, or the page itself while it has no panel.
    def page_from_the_panel(self, page: Rectangle, panel: SimulatedPanel | None) -> Rectangle:
        shift = page.width - panel.width if self.is_right and panel is not None else 0
        return Rectangle(page.left + shift, page.top, page.width, page.height)

    # Puts the panel at the right side of the page, or at the left side.
    def put(self, is_right: bool) -> None:
        self.is_right = is_right

    # Takes a press on the header. The fault ignores it once the panel stands at the right side.
    def press(self, faults: frozenset[Fault]) -> None:
        self._held = not self.is_right or Fault.MOVED_PANEL_IGNORES_A_DRAG not in faults

    # Takes a release over the right or the left half of the page, where the dragged panel goes, and returns whether it
    # moved. The fault leaves it.
    def release(self, is_right: bool, faults: frozenset[Fault]) -> bool:
        moves = self._held and is_right != self.is_right and Fault.PANEL_DRAG_MOVES_NOTHING not in faults
        self._held = False

        if moves:
            self.put(is_right)

        return moves

    # Takes the key Escape, which ends the drag, unless the fault leaves it.
    def escape(self, faults: frozenset[Fault]) -> None:
        self._held = self._held and Fault.ESCAPE_LEAVES_THE_DRAG_OF_A_PANEL in faults
