from case_fakes.fault import Fault
from case_fakes.region import Region
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_clicks import SimulatedClicks
from case_fakes.simulated_parts import SimulatedParts
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_tab_drag import SimulatedTabDrag
from cases.operating_system import OperatingSystem
from driver.mouse_button import MouseButton
from driver.point import Point


# The mouse over the simulated app: where the pointer is, what lies under it, the drag of a tab and the wheel. It hands
# each click with the region under the pointer to SimulatedClicks.
class SimulatedMouse:
    # Starts at the corner of the screen with no button held. The system decides which click opens a menu.
    def __init__(self, parts: SimulatedParts, system: OperatingSystem, faults: frozenset[Fault]) -> None:
        self._parts = parts
        self._system = system
        self._faults = faults
        self._clicks = SimulatedClicks(parts, system, faults)
        self._tab_drag = SimulatedTabDrag(faults)
        self.place = Point(0, 0)

    # Whether the other window lies under the pointer.
    @property
    def is_covered(self) -> bool:
        return not self._parts.window.takes_pointer_at(self.place)

    # Moves the pointer, which moves a dragged tab.
    def move(self, point: Point) -> None:
        self.place = point
        self._tab_drag.follow(point)

        if Fault.DRAG_MOVES_NOTHING in self._faults:
            return

        entries = self._parts.tabs.entries

        if self._is_over_pages():
            self._tab_drag.put_back(entries)
        else:
            self._tab_drag.move(entries, self._parts.layout().entry_region(point), point)

    # Clicks count times where the pointer is. A click that closed a tab is the last one of a double click, and a right
    # click opens the menu of the tab under it. Each other click closes an open menu.
    def click(self, button: MouseButton, count: int, is_control_held: bool) -> None:
        if self.is_covered:
            return

        self._parts.focus.take_click()

        if self._is_right_click(button, is_control_held):
            self._open_menu(self._region())
            return

        for _ in range(count):
            region = self._region()
            self._parts.menu.close()

            if region is None:
                continue

            self._clicks.click(button, region)

            if (region.kind == RegionKind.CLOSE_BUTTON
                and Fault.DOUBLE_CLICK_ON_AN_X_HITS_THE_NEXT_TAB not in self._faults):
                return

    # Presses the button where the pointer is: on a tab it selects the tab and may start a drag.
    def press(self, button: MouseButton) -> None:
        region = self._region()

        if self.is_covered or button != MouseButton.LEFT or region is None:
            return

        if region.kind == RegionKind.TAB and isinstance(region.item, SimulatedTab):
            self._clicks.click_tab(region.item)
            self._tab_drag.press(region.item, self._parts.tabs.entries.index(region.item), self.place)

    # Releases the button, which ends a drag and drops a tab dragged over the pages.
    def release(self) -> None:
        tab = self._tab_drag.tab

        if tab is not None and not self.is_covered and self._is_over_pages():
            self._parts.docking.drop(tab, self.place)

        if not (self.is_covered and Fault.DRAG_SURVIVES_A_RELEASE_OVER_ANOTHER_WINDOW in self._faults):
            self._tab_drag.release()

    # Turns the wheel where the pointer is, which scrolls the contents that a case brought into the page, or the
    # Settings page unless the matching fault is planted.
    def turn_wheel(self, notches: int) -> None:
        region = self._region()

        if region is None or not isinstance(region.item, SimulatedTab):
            return

        tab = region.item

        if region.kind == RegionKind.CONTENTS and tab.contents is not None:
            tab.contents.scroll(notches)
        elif (region.kind == RegionKind.PAGE and tab.shows_settings
            and Fault.WHEEL_LEAVES_THE_SETTINGS_PAGE not in self._faults):
            tab.scroll_settings(notches)

    # The region under the pointer.
    def _region(self) -> Region | None:
        return self._parts.layout().region_at(self.place)

    # Whether the pointer lies on a page, and not on the strip or outside the window.
    def _is_over_pages(self) -> bool:
        region = self._region()
        return region is not None and region.page_tab is not None

    # Whether a click of the button is a right click: on a Mac, one of the left button is too while Control is held,
    # unless the matching fault is planted.
    def _is_right_click(self, button: MouseButton, is_control_held: bool) -> bool:
        return button == MouseButton.RIGHT or (self._system == OperatingSystem.MACOS and button == MouseButton.LEFT
            and is_control_held and Fault.MAC_TAKES_A_CONTROL_CLICK_FOR_A_LEFT_CLICK not in self._faults)

    # Opens the menu of the tab that the region belongs to, at the pointer.
    def _open_menu(self, region: Region | None) -> None:
        if (region is not None and isinstance(region.item, SimulatedTab)
            and region.kind in (RegionKind.TAB, RegionKind.CLOSE_BUTTON)
            and Fault.MENU_CLOSES_AT_THE_RELEASE not in self._faults):
            self._parts.menu.open(region.item, self.place)
