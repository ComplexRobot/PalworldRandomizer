from dataclasses import replace

from case_fakes.border_moving_app import BorderMovingApp
from case_fakes.fault import Fault
from case_fakes.simulated_app import BOUNDS
from case_fakes.simulated_panel import SimulatedPanel
from cases.geometry import contains, right
from cases.panel_cases import HIDE_PANEL
from cases.panel_move_cases import MOVE_BUTTON
from driver.control import Control
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.rectangle import Rectangle
from driver.role import Role


# The simulated app with all that changes the places and the sizes of the parts of a page: the border of
# BorderMovingApp, the button that moves the panel, which lies in the header left of the one that hides it, and the
# drag of the header.
class DockingApp(BorderMovingApp):
    # ControlReader: the controls of the app, and the button that moves the panel while the panel is open.
    def read_controls(self) -> Control:
        root = super().read_controls()
        hide = self._hide_button()

        if hide is None:
            return root

        move = Control(Role.BUTTON, MOVE_BUTTON, replace(hide, left=hide.left - hide.width))
        return replace(root, children=(*root.children, move))

    # InputDevice: presses the button, which takes hold of the header of the panel when the pointer is on it and not on
    # the button that hides the panel.
    def press_button(self, button: MouseButton) -> None:
        super().press_button(button)
        hide, panel = self._hide_button(), self._selected.panel

        if hide is None or panel is None or button != MouseButton.LEFT or self._covered():
            return

        header = Rectangle(right(hide) - panel.width, hide.top, panel.width, hide.height)

        if contains(header, self._pointer) and not contains(hide, self._pointer):
            self._selected.panel_move.press()

    # InputDevice: releases the button, which moves the dragged panel with the contents in it.
    def release_button(self, button: MouseButton) -> None:
        super().release_button(button)
        contents = self._selected.contents
        moved = self._selected.panel_move.release(self._pointer.left > BOUNDS.center.left, self._faults)

        if moved and contents is not None:
            contents.move(self._faults)

    # InputDevice: presses the key, which ends the drag of the panel when it is Escape.
    def press_key(self, key: Key | str) -> None:
        super().press_key(key)

        if key == Key.ESCAPE and self.has_focus:
            self._selected.panel_move.escape(self._faults)

    # Hides the panel or opens it again, which the planted fault takes from the contents of an opened panel.
    def _press_panel_button(self, panel: SimulatedPanel, fault: Fault) -> None:
        super()._press_panel_button(panel, fault)

        if not panel.is_hidden and self._selected.contents is not None:
            self._selected.contents.reopen(self._faults)

    # The area of the button that hides the panel, or None while the page has no open panel.
    def _hide_button(self) -> Rectangle | None:
        controls = super().read_controls().walk()
        return next((control.bounds for control in controls if control.name == HIDE_PANEL), None)
