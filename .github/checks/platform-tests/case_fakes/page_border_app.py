from collections.abc import Callable
from dataclasses import dataclass, replace

from case_fakes.border_drag import BorderDrag
from case_fakes.fault import Fault
from case_fakes.simulated_app import BOUNDS, SimulatedApp
from case_fakes.simulated_docks import DOCKED_SHARE
from case_fakes.simulated_layout import PAGES_TOP
from case_fakes.simulated_tab import SimulatedTab
from cases.contents_state import ContentsState
from cases.geometry import contains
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


# The border at the right of a page that is docked at the left edge: the share of the width that lies before its end,
# and whether it has the keys.
@dataclass(eq=False)
class PageBorder:
    share: float = DOCKED_SHARE
    has_keys: bool = False

    # The area of the border, which lies over the end of the docked page.
    @property
    def area(self) -> Rectangle:
        return Rectangle(BOUNDS.left + BOUNDS.width * self.share - BORDER_WIDTH, BOUNDS.top + PAGES_TOP, BORDER_WIDTH,
            BOUNDS.height - PAGES_TOP)


# The simulated app with the border between the page of a tab that is docked at the left edge and the page beside it.
# The cases dock one tab there and no other one, so the border knows no other place. The app follows the drag of this
# border and of any other one that a derived class takes hold of.
class PageBorderApp(SimulatedApp):
    # Starts with the border where it stands once a tab docks, and with no drag of a border.
    def _reset(self) -> None:
        super()._reset()
        self._page_border = PageBorder()
        self._border_drag = BorderDrag(self._faults)

    # ControlReader: the controls of the app, with the border while a page is docked at the left edge. The border goes
    # by the title of that page.
    def read_controls(self) -> Control:
        root = super().read_controls()

        if self._left_tab() is None:
            return root

        border = Control(Role.SEPARATOR, NEW_TAB, self._page_border.area, focused=self._page_border.has_keys)
        return replace(root, children=(*root.children, border))

    # The state of the contents of the name, with the focus on the border while that has the keys.
    def contents_state(self, name: str) -> ContentsState:
        state = super().contents_state(name)
        return replace(state, focused=NEW_TAB) if self._page_border.has_keys else state

    # InputDevice: moves the pointer, and a dragged border as far as the pointer went since its press.
    def move_pointer(self, point: Point) -> None:
        super().move_pointer(point)
        self._border_drag.follow(point.left)

    # InputDevice: clicks, which takes the keys from the border.
    def click(self, button: MouseButton, count: int) -> None:
        self._page_border.has_keys = False
        super().click(button, count)

    # InputDevice: presses the button, which takes hold of the border under the pointer and gives it the keys. The page
    # in use stays in use, unless the matching fault brings the docked one into use.
    def press_button(self, button: MouseButton) -> None:
        super().press_button(button)
        border = self._page_border
        share = border.share
        tab = self._left_tab()

        # Moves the border by the distance from the share that it had at the press.
        def move(distance: float) -> None:
            self._give_share(share + distance / BOUNDS.width)

        if tab is None or not self._take_hold(button, border.area, move):
            return

        if Fault.BORDER_BRINGS_ITS_PAGE_INTO_USE in self._faults:
            self._select(tab)

        border.has_keys = True
        self._search_focused = False

        if self._selected.contents is not None:
            self._selected.contents.focused = False

    # InputDevice: releases the button, which ends the drag of the border.
    def release_button(self, button: MouseButton) -> None:
        super().release_button(button)
        self._border_drag.release()

    # InputDevice: presses the key. An arrow key moves the border with the keys, and Escape ends its drag and brings its
    # place back.
    def press_key(self, key: Key | str) -> None:
        border = self._page_border

        if border.has_keys and self.has_focus and key in KEY_DISTANCES:
            self.canceled_key = True

            if Fault.ARROW_KEYS_LEAVE_THE_BORDER_ALONE not in self._faults:
                self._give_share(border.share + KEY_DISTANCES[key] / BOUNDS.width)

            return

        super().press_key(key)

        if key == Key.ESCAPE and self.has_focus:
            self._border_drag.escape()

    # Takes hold of the border in the area, if any, when the left button went down on it, and returns whether it did.
    # Move moves the border by a distance from where it is now.
    def _take_hold(self, button: MouseButton, area: Rectangle | None, move: Callable[[float], None]) -> bool:
        is_hit = (area is not None and button == MouseButton.LEFT and not self._covered()
            and contains(area, self._pointer))

        if is_hit:
            self._border_drag.press(self._pointer.left, move)

        return is_hit

    # The open tab that is docked at the left edge, or None.
    def _left_tab(self) -> SimulatedTab | None:
        return next((tab for tab in self._open_tabs() if self._docks.edge_of(tab) == WindowEdge.LEFT), None)

    # Moves the border to the share, and both pages with it. Of the faults, one leaves the pages as they are, and the
    # others take something from the contents of the docked page or of the page beside it.
    def _give_share(self, share: float) -> None:
        self._page_border.share = share
        tab = self._left_tab()

        if tab is None or Fault.PAGES_LEAVE_THEIR_BORDER_ALONE in self._faults:
            return

        self._docks.set_share(tab, share)
        docked = tab.contents
        middle = self._docks.middle(self._open_tabs())
        beside = None if middle is None else middle.contents

        if docked is not None and Fault.RESIZED_PAGE_LOSES_THE_TYPED_TEXT in self._faults:
            docked.text = ""

        if docked is not None and Fault.RESIZED_PAGE_LOSES_THE_SELECTED_TEXT in self._faults:
            docked.selected_length = 0

        if beside is not None and Fault.RESIZED_PAGE_LOSES_THE_SCROLL_POSITION in self._faults:
            beside.down = 0
