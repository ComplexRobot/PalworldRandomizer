from collections.abc import Callable
from dataclasses import replace

from case_fakes.border_drag import BorderDrag
from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.simulated_app import SimulatedApp
from case_fakes.simulated_dates import SimulatedDates
from case_fakes.simulated_docks import DOCKED_SHARE
from case_fakes.simulated_languages import SimulatedLanguages
from case_fakes.simulated_layout import PAGES_TOP
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_window import BOUNDS
from cases.geometry import bottom, contains
from cases.new_tab_page import NEW_TAB
from cases.window_edge import WindowEdge
from driver.control import Control
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role

# The width of a border.
BORDER_WIDTH = 8

# How far each arrow key moves the border.
KEY_DISTANCES = {Key.LEFT: -16, Key.RIGHT: 16}


# The area of a border whose left upper corner is at the left and the top, down to the bottom of the window.
def border_area(left: float, top: float) -> Rectangle:
    return Rectangle(left, top, BORDER_WIDTH, bottom(BOUNDS) - top)


# The simulated app with the border between the page of a tab that is docked at the left edge and the page beside it.
# The cases dock one tab there and no other one, so the border knows no other place. The app follows the drag of this
# border and of any other one that a derived class takes hold of.
class PageBorderApp(SimulatedApp):
    # Starts with the border where it stands once a tab docks, which the share of the width before its end tells, and
    # with no drag of a border.
    def _reset(self, languages: SimulatedLanguages, dates: SimulatedDates) -> None:
        super()._reset(languages, dates)
        self._border_share = DOCKED_SHARE
        self._border_drag = BorderDrag(self._faults)

    # ControlReader: the controls of the app, with the border while a page is docked at the left edge. The border goes
    # by the title of that page.
    def read_controls(self) -> Control:
        root = super().read_controls()

        if self._left_tab() is None:
            return root

        border = Control(Role.SEPARATOR, NEW_TAB, self._page_border(),
            focused=self._parts.focus.focused is FocusPlace.PAGE_BORDER)
        return replace(root, children=(*root.children, border))

    # InputDevice: moves the pointer, and a dragged border as far as the pointer went since its press.
    def move_pointer(self, point: Point) -> None:
        super().move_pointer(point)
        self._border_drag.follow(point.left)

    # InputDevice: presses the button, which takes hold of the border under the pointer and gives it the focus. The page
    # in use stays in use, unless the matching fault brings the docked one into use.
    def press_button(self, button: MouseButton) -> None:
        super().press_button(button)
        share = self._border_share
        tab = self._left_tab()

        # Moves the border by the distance from the share that it had at the press.
        def move(distance: float) -> None:
            self._give_share(share + distance / BOUNDS.width)

        if tab is None or not self._take_hold(button, self._page_border(), move):
            return

        if Fault.BORDER_BRINGS_ITS_PAGE_INTO_USE in self._faults:
            self._parts.focus.select(tab)

        self._parts.focus.give(FocusPlace.PAGE_BORDER)

    # InputDevice: releases the button, which ends the drag of the border.
    def release_button(self, button: MouseButton) -> None:
        super().release_button(button)
        self._border_drag.release()

    # InputDevice: presses the key. An arrow key moves the border with the focus, and Escape ends its drag and brings
    # its place back.
    def press_key(self, key: Key | str) -> None:
        if self._parts.focus.focused is FocusPlace.PAGE_BORDER and self.has_focus and key in KEY_DISTANCES:
            self.canceled_key = True

            if Fault.ARROW_KEYS_LEAVE_THE_BORDER_ALONE not in self._faults:
                self._give_share(self._border_share + KEY_DISTANCES[key] / BOUNDS.width)

            return

        super().press_key(key)

        if key == Key.ESCAPE and self.has_focus:
            self._border_drag.escape()

    # Takes hold of the border in the area, if any, when the left button went down on it, and returns whether it did.
    # Move moves the border by a distance from where it is now.
    def _take_hold(self, button: MouseButton, area: Rectangle | None, move: Callable[[float], None]) -> bool:
        is_hit = area is not None and self._is_pressed(button, area)

        if is_hit:
            self._border_drag.press(self._mouse.place.left, move)

        return is_hit

    # Whether a press of the button is one of the left button on the area, which the other window does not cover there.
    def _is_pressed(self, button: MouseButton, area: Rectangle) -> bool:
        return button == MouseButton.LEFT and not self._mouse.is_covered and contains(area, self._mouse.place)

    # The area of the border, which lies over the end of the docked page.
    def _page_border(self) -> Rectangle:
        return border_area(BOUNDS.left + BOUNDS.width * self._border_share - BORDER_WIDTH, BOUNDS.top + PAGES_TOP)

    # The open tab that is docked at the left edge, or None.
    def _left_tab(self) -> SimulatedTab | None:
        parts = self._parts
        return next((tab for tab in parts.tabs.opened if parts.docks.edge_of(tab) == WindowEdge.LEFT), None)

    # Moves the border to the share, and both pages with it. Of the faults, one leaves the pages as they are, and the
    # others take something from the contents of the docked page or of the page beside it.
    def _give_share(self, share: float) -> None:
        self._border_share = share
        tab = self._left_tab()

        if tab is None or Fault.PAGES_LEAVE_THEIR_BORDER_ALONE in self._faults:
            return

        self._parts.docks.set_share(tab, share)
        middle = self._parts.tabs.middle

        if tab.contents is not None:
            tab.contents.lose(self._faults, Fault.RESIZED_PAGE_LOSES_THE_TYPED_TEXT,
                Fault.RESIZED_PAGE_LOSES_THE_SELECTED_TEXT)

        if middle is not None and middle.contents is not None:
            middle.contents.lose(self._faults, Fault.RESIZED_PAGE_LOSES_THE_SCROLL_POSITION)
