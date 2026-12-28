from dataclasses import replace

from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.panel_border_app import PanelBorderApp
from case_fakes.simulated_window import BOUNDS
from cases.geometry import contains, right
from cases.panel_cases import HIDE_PANEL
from cases.panel_move_cases import MOVE_BUTTON
from driver.control import Control
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.rectangle import Rectangle
from driver.role import Role


# The simulated app with what moves the panel of a page: the button that opens the menu of its places, which lies in the
# header left of the one that hides the panel, and the drag of the header.
class DockingApp(PanelBorderApp):
    # ControlReader: the controls of the app, and the button that moves the panel while the panel is open.
    def read_controls(self) -> Control:
        root = super().read_controls()
        hide = self._hide_button()

        if hide is None:
            return root

        move = Control(Role.BUTTON, MOVE_BUTTON, replace(hide, left=hide.left - hide.width),
            focused=self._parts.focus.focused is FocusPlace.MOVE_BUTTON)
        return replace(root, children=(*root.children, move))

    # InputDevice: presses the button, which takes hold of the header of the panel when the pointer is on it and not on
    # the button that hides the panel.
    def press_button(self, button: MouseButton) -> None:
        super().press_button(button)
        hide, tab = self._hide_button(), self._parts.focus.selected

        if hide is None or tab.panel is None:
            return

        header = Rectangle(right(hide) - tab.panel.width, hide.top, tab.panel.width, hide.height)

        if self._is_pressed(button, header) and not contains(hide, self._mouse.place):
            tab.panel_move.press(self._faults)

    # InputDevice: releases the button, which moves the dragged panel with the contents in it. Of the faults, one takes
    # their scroll position, and one the focus.
    def release_button(self, button: MouseButton) -> None:
        super().release_button(button)
        tab = self._parts.focus.selected
        moved = tab.panel_move.release(self._mouse.place.left > BOUNDS.center.left, self._faults)

        if moved and tab.contents is not None:
            tab.contents.lose(self._faults, Fault.MOVED_PANEL_LOSES_THE_SCROLL_POSITION)

        if moved and Fault.MOVED_PANEL_LOSES_THE_FOCUS in self._faults:
            self._parts.focus.give(None)

    # InputDevice: presses the key, which ends the drag of the panel when it is Escape.
    def press_key(self, key: Key | str) -> None:
        super().press_key(key)

        if key == Key.ESCAPE and self.has_focus:
            self._parts.focus.selected.panel_move.escape(self._faults)

    # The area of the button that hides the panel, or None while the page has no open panel.
    def _hide_button(self) -> Rectangle | None:
        controls = super().read_controls().walk()
        return next((control.bounds for control in controls if control.name == HIDE_PANEL), None)
