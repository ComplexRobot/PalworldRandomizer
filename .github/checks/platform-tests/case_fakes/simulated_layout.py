from case_fakes.region import Region
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_undo_item import SimulatedUndoItem
from cases.geometry import bottom, contains, right
from cases.window_button import RESTORE, WindowButton
from driver.control import Control
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role

ROW_HEIGHT = 30
ICON_ROOM = 30
TAB_WIDTH = 120
UNDO_ITEM_WIDTH = 80
PLUS_WIDTH = 30
TRAILING_BUTTON_NAMES = ("Language", "Settings")
TRAILING_BUTTON_WIDTH = 35
WINDOW_BUTTON_WIDTH = 40
CLOSE_BUTTON_SIZE = 16
GRIP_SIZE = 4
SEARCH_BOX = Rectangle(100, 100, 300, 30)


# The simulated app window's controls and the regions that its input lands on, for one state of the app: the icon,
# the strip's entries in rows, two trailing buttons, the window buttons when the app draws them, and the search box of
# the selected tab's page. The entries lie above the buttons, so that they take the input where they overlap.
class SimulatedLayout:
    # Lays the entries out in the window's bounds. The first row ends before the trailing buttons, or at the
    # window's right edge when cover_buttons is set and the entries do not fit. The maximize button has the name Restore
    # when restores is set.
    def __init__(self, window: Rectangle, entries: list[SimulatedTab | SimulatedUndoItem],
        selected: SimulatedTab, search_focused: bool, window_buttons: bool, cover_buttons: bool,
        restores: bool = False) -> None:
        button_room = len(WindowButton) * WINDOW_BUTTON_WIDTH if window_buttons else 0
        trailing_left = right(window) - button_room - len(TRAILING_BUTTON_NAMES) * TRAILING_BUTTON_WIDTH
        widths = [TAB_WIDTH if isinstance(entry, SimulatedTab) else UNDO_ITEM_WIDTH for entry in entries]
        start = window.left + ICON_ROOM
        first_row_end = right(window) if cover_buttons and start + sum(widths) + PLUS_WIDTH > trailing_left \
            else trailing_left
        places = _rows(window, start, first_row_end, widths + [PLUS_WIDTH])
        strip_height = bottom(places[-1]) - window.top
        self._regions: list[Region] = []
        self._add_grip(window)
        entry_controls = self._entries(entries, places, selected)
        header = self._window_buttons(window, button_room, restores) if window_buttons else []
        header += self._trailing_buttons(window, trailing_left)
        tab_list = Control(Role.TAB_LIST, "Open tabs",
            Rectangle(start, window.top, right(window) - start, strip_height), "", None, False, False,
            (Control(Role.OTHER, "", window, "", None, False, False,
                tuple(control for control in entry_controls if control.role == Role.TAB)),))
        strip_buttons = Control(Role.OTHER, tab_list.name, Rectangle(start, window.top + strip_height, 0, 0), "", None,
            False, False, tuple(control for control in entry_controls if control.role == Role.BUTTON))
        icon = Rectangle(window.left + 5, window.top + 5, 20, 20)
        self._regions.append(Region(RegionKind.ICON, icon))
        search = Rectangle(window.left + SEARCH_BOX.left, window.top + SEARCH_BOX.top, SEARCH_BOX.width,
            SEARCH_BOX.height)
        self._regions.append(Region(RegionKind.SEARCH_BOX, search))
        self._regions.append(Region(RegionKind.STRIP_SPACE, Rectangle(window.left, window.top, window.width,
            strip_height)))
        self._regions.append(Region(RegionKind.PAGE, window))
        icon_control = Control(Role.OTHER, "", icon, "", None, False, False, ())
        search_control = Control(Role.TEXT_BOX, "Search", search, selected.text, selected.caret, search_focused,
            False, ())
        self.root = Control(Role.DOCUMENT, "Palworld Randomizer", window, "", None, False, False, (
            Control(Role.OTHER, "", window, "", None, False, False, (icon_control, tab_list,
                strip_buttons, *header)),
            Control(Role.OTHER, "", window, "", None, False, False, (search_control,))))

    # The first region under the point, or None outside the window.
    def region_at(self, point: Point) -> Region | None:
        return next((region for region in self._regions if contains(region.area, point)), None)

    # The region of the entry, which the drag moves before or after.
    def entry_region(self, point: Point) -> Region | None:
        region = self.region_at(point)
        return region if region is not None and region.kind in (RegionKind.TAB, RegionKind.UNDO_ITEM,
            RegionKind.PLUS) else None

    # Adds the region of the window's bottom right corner.
    def _add_grip(self, window: Rectangle) -> None:
        self._regions.append(Region(RegionKind.GRIP, Rectangle(right(window) - GRIP_SIZE, bottom(window) - GRIP_SIZE,
            GRIP_SIZE, GRIP_SIZE)))

    # Adds the regions of the three window buttons at the top right and returns their controls.
    def _window_buttons(self, window: Rectangle, button_room: float, restores: bool) -> list[Control]:
        controls = []

        for index, button in enumerate(WindowButton):
            area = Rectangle(right(window) - button_room + index * WINDOW_BUTTON_WIDTH, window.top,
                WINDOW_BUTTON_WIDTH, ROW_HEIGHT)
            self._regions.append(Region(RegionKind.WINDOW_BUTTON, area, button))
            name = RESTORE if restores and button is WindowButton.MAXIMIZE else button.value
            controls.append(Control(Role.BUTTON, name, area, "", None, False, False, ()))

        return controls

    # Adds the regions of the language button and the gear and returns their controls.
    def _trailing_buttons(self, window: Rectangle, trailing_left: float) -> list[Control]:
        areas = [Rectangle(trailing_left + index * TRAILING_BUTTON_WIDTH, window.top, TRAILING_BUTTON_WIDTH,
            ROW_HEIGHT) for index in range(len(TRAILING_BUTTON_NAMES))]
        self._regions.extend(Region(RegionKind.TRAILING_BUTTON, area) for area in areas)
        return [Control(Role.BUTTON, name, area, "", None, False, False, ())
            for name, area in zip(TRAILING_BUTTON_NAMES, areas)]

    # Adds the regions of the entries and their close buttons, the plus last, and returns their controls. The control of
    # a tab ends where that of its close button, right after it, starts, while the tab's region is the whole entry.
    def _entries(self, entries: list[SimulatedTab | SimulatedUndoItem], places: list[Rectangle],
        selected: SimulatedTab) -> list[Control]:
        controls = []

        for entry, place in zip(entries, places):
            if isinstance(entry, SimulatedTab):
                close = Rectangle(right(place) - CLOSE_BUTTON_SIZE - 4, place.top + 7, CLOSE_BUTTON_SIZE,
                    CLOSE_BUTTON_SIZE)
                self._regions.append(Region(RegionKind.CLOSE_BUTTON, close, entry))
                self._regions.append(Region(RegionKind.TAB, place, entry))
                tab = Rectangle(place.left, place.top, close.left - place.left, place.height)
                controls.append(Control(Role.TAB, "New Tab", tab, "", None, False, entry is selected, ()))
                controls.append(Control(Role.BUTTON, "Close tab New Tab", close, "", None, False, False, ()))
            else:
                self._regions.append(Region(RegionKind.UNDO_ITEM, place, entry))
                controls.append(Control(Role.BUTTON, "Undo", place, "", None, False, False, ()))

        self._regions.append(Region(RegionKind.PLUS, places[-1]))
        controls.append(Control(Role.BUTTON, "New tab", places[-1], "", None, False, False, ()))
        return controls


# The places of entries of the widths in rows from the start: the first row ends at first_row_end, the others start
# at the window's left edge and end at its right edge.
def _rows(window: Rectangle, start: float, first_row_end: float, widths: list[float]) -> list[Rectangle]:
    places = []
    left = start
    top = window.top
    row_end = first_row_end

    for width in widths:
        if left + width > row_end and left > window.left:
            left = window.left
            top += ROW_HEIGHT
            row_end = right(window)

        places.append(Rectangle(left, top, width, ROW_HEIGHT))
        left += width

    return places
