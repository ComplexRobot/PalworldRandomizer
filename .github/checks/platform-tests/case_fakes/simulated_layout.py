from case_fakes.entry import Entry
from case_fakes.fault import Fault
from case_fakes.region import Region
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_languages import LANGUAGE_NAMES, SimulatedLanguages
from case_fakes.simulated_menu import SimulatedMenu
from case_fakes.simulated_panel import SimulatedPanel
from case_fakes.simulated_tab import SimulatedTab
from cases.geometry import bottom, contains, right
from cases.new_tab_page import PAGES
from cases.panel_cases import MOVE_BUTTON
from cases.tab_cases import MOVE_RIGHT
from cases.window_button import WindowButton
from cases.window_cases import STRIP_END_NAMES, STRIP_END_SPACE
from driver.control import Control
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from fakes.controls import APP_TITLE

ROW_HEIGHT = 30
ICON_ROOM = 30
TAB_WIDTH = 120
UNDO_ITEM_WIDTH = 80
PLUS_WIDTH = 30
TRAILING_BUTTON_WIDTH = 35
LIST_ROW_WIDTH = 100
WINDOW_BUTTON_WIDTH = 40
CLOSE_BUTTON_SIZE = 16
# The place of the X in its tab: how far its right edge lies from that of the tab, and how far it lies below the top.
CLOSE_BUTTON_RIGHT = 4
CLOSE_BUTTON_TOP = 7
SEARCH_BOX = Rectangle(100, 100, 300, 30)
# How far the first page button lies below the top of the window, and the width of a panel and of the button in its
# header.
PAGE_BUTTONS_TOP = 150
PANEL_WIDTH = 200
PANEL_BUTTON_WIDTH = 30


# The simulated app window's controls and the regions that its input lands on, for one state of the app: the strip's
# entries in rows beside the room of the icon, two trailing buttons, the window buttons when the app draws them, the
# rows of the open language list, the row MOVE_RIGHT of the open menu of a tab, and the page of the selected tab. That
# is the New Tab page with its search box and page buttons, or a page with the header of its panel. The rows of the menu
# and of the list lie above all, and the entries above the buttons, so that they take the input where they overlap.
class SimulatedLayout:
    # Lays the entries out in the window's bounds. The first row ends before the trailing buttons. Of the faults, one
    # ends it at the window's right edge when the entries do not fit, and one moves the trailing buttons into the last
    # row.
    def __init__(self, window: Rectangle, entries: list[Entry], selected: SimulatedTab, search_focused: bool,
        window_buttons: bool, languages: SimulatedLanguages, menu: SimulatedMenu | None,
        faults: frozenset[Fault]) -> None:
        cover_buttons = Fault.WRAPPED_TABS_COVER_THE_WINDOW_BUTTONS in faults
        button_room = len(WindowButton) * WINDOW_BUTTON_WIDTH if window_buttons else 0
        trailing_left = right(window) - button_room - STRIP_END_SPACE - len(STRIP_END_NAMES) * TRAILING_BUTTON_WIDTH
        widths = [TAB_WIDTH if isinstance(entry, SimulatedTab) else UNDO_ITEM_WIDTH for entry in entries]
        start = window.left + ICON_ROOM
        first_row_end = right(window) if cover_buttons and start + sum(widths) + PLUS_WIDTH > trailing_left \
            else trailing_left
        places = _rows(window, start, first_row_end, widths + [PLUS_WIDTH])
        strip_height = bottom(places[-1]) - window.top
        trailing_top = places[-1].top if Fault.STRIP_END_FOLLOWS_WRAPPED_TABS in faults else window.top
        self._regions: list[Region] = []
        menu_rows = self._menu_rows(menu)
        language_rows = self._language_rows(trailing_left, trailing_top + ROW_HEIGHT, languages)
        entry_controls = self._entries(entries, places, selected)
        header = self._window_buttons(window, button_room) if window_buttons else []
        header += self._trailing_buttons(trailing_left, trailing_top) + language_rows + menu_rows
        tabs = tuple(control for control in entry_controls if control.role == Role.TAB)
        tab_list = Control(Role.TAB_LIST, "Open tabs",
            Rectangle(start, window.top, right(window) - start, strip_height),
            children=(Control(Role.OTHER, "", window, children=tabs),))
        strip_buttons = Control(Role.OTHER, tab_list.name, Rectangle(start, window.top + strip_height, 0, 0),
            children=tuple(control for control in entry_controls if control.role == Role.BUTTON))
        page = self._new_tab_page(window, selected, search_focused) if selected.panel is None \
            else self._panel(window, selected.panel)
        self._regions.append(Region(RegionKind.PAGE, window))
        self.root = Control(Role.DOCUMENT, APP_TITLE, window, children=(
            Control(Role.OTHER, "", window, children=(tab_list, strip_buttons, *header)),
            Control(Role.OTHER, "", window, children=tuple(page))))

    # The first region under the point, or None outside the window.
    def region_at(self, point: Point) -> Region | None:
        return next((region for region in self._regions if contains(region.area, point)), None)

    # The region of the entry, which the drag moves before or after.
    def entry_region(self, point: Point) -> Region | None:
        region = self.region_at(point)
        return region if region is not None and region.kind in (RegionKind.TAB, RegionKind.UNDO_ITEM,
            RegionKind.PLUS) else None

    # Adds the regions of the search box and of the page buttons that match its text, and returns their controls.
    def _new_tab_page(self, window: Rectangle, selected: SimulatedTab, search_focused: bool) -> list[Control]:
        search = Rectangle(window.left + SEARCH_BOX.left, window.top + SEARCH_BOX.top, SEARCH_BOX.width,
            SEARCH_BOX.height)
        self._regions.append(Region(RegionKind.SEARCH_BOX, search))
        names = [name for name in PAGES if selected.text.lower() in name.lower()]
        top = window.top + PAGE_BUTTONS_TOP
        areas = [Rectangle(search.left, top + place * ROW_HEIGHT, SEARCH_BOX.width, ROW_HEIGHT)
            for place in range(len(names))]
        self._regions.extend(Region(RegionKind.PAGE_BUTTON, area) for area in areas)
        return [Control(Role.TEXT_BOX, "Search", search, selected.text, selected.caret, search_focused),
            *(Control(Role.BUTTON, name, area) for name, area in zip(names, areas))]

    # Adds the region of the header of the panel at its side of the page, and returns the control of its button.
    def _panel(self, window: Rectangle, panel: SimulatedPanel) -> list[Control]:
        left = right(window) - PANEL_WIDTH if panel.is_right else window.left
        header = Rectangle(left, window.top + SEARCH_BOX.top, PANEL_WIDTH, ROW_HEIGHT)
        self._regions.append(Region(RegionKind.PANEL_HEADER, header))
        return [Control(Role.BUTTON, MOVE_BUTTON, Rectangle(right(header) - PANEL_BUTTON_WIDTH, header.top,
            PANEL_BUTTON_WIDTH, ROW_HEIGHT))]

    # The controls of the three window buttons at the top right. The entries of the strip take the input over them.
    def _window_buttons(self, window: Rectangle, button_room: float) -> list[Control]:
        return [Control(Role.BUTTON, button.value, Rectangle(right(window) - button_room + index * WINDOW_BUTTON_WIDTH,
            window.top, WINDOW_BUTTON_WIDTH, ROW_HEIGHT))
            for index, button in enumerate(WindowButton)]

    # Adds the regions of the language button and the settings button and returns their controls.
    def _trailing_buttons(self, left: float, top: float) -> list[Control]:
        areas = [Rectangle(left + index * TRAILING_BUTTON_WIDTH, top, TRAILING_BUTTON_WIDTH, ROW_HEIGHT)
            for index in range(len(STRIP_END_NAMES))]
        self._regions.extend(map(Region, (RegionKind.LANGUAGE_BUTTON, RegionKind.SETTINGS_BUTTON), areas))
        return [Control(Role.BUTTON, name, area) for name, area in zip(STRIP_END_NAMES, areas)]

    # Adds the region of the row of the menu of a tab, none while no menu is open, and returns its control.
    def _menu_rows(self, menu: SimulatedMenu | None) -> list[Control]:
        if menu is None:
            return []

        area = Rectangle(menu.place.left, menu.place.top, LIST_ROW_WIDTH, ROW_HEIGHT)
        self._regions.append(Region(RegionKind.MENU_ROW, area, menu.tab))
        return [Control(Role.OTHER, MOVE_RIGHT, area)]

    # Adds the regions of the rows of the language list, none while it is closed, and returns their controls.
    def _language_rows(self, left: float, top: float, languages: SimulatedLanguages) -> list[Control]:
        if languages.focused_row is None:
            return []

        areas = [Rectangle(left, top + place * ROW_HEIGHT, LIST_ROW_WIDTH, ROW_HEIGHT)
            for place in range(len(LANGUAGE_NAMES))]
        self._regions.extend(Region(RegionKind.LANGUAGE_ROW, area, language=place) for place, area in enumerate(areas))
        return [Control(Role.OTHER, name, area, focused=place == languages.focused_row,
            selected=place == languages.chosen) for place, (name, area) in enumerate(zip(LANGUAGE_NAMES, areas))]

    # Adds the regions of the entries and their close buttons, the plus last, and returns their controls. The control of
    # a tab ends where that of its close button, right after it, starts, while the tab's region is the whole entry.
    def _entries(self, entries: list[Entry], places: list[Rectangle], selected: SimulatedTab) -> list[Control]:
        controls = []

        for entry, place in zip(entries, places):
            if isinstance(entry, SimulatedTab):
                close = Rectangle(right(place) - CLOSE_BUTTON_RIGHT - CLOSE_BUTTON_SIZE, place.top + CLOSE_BUTTON_TOP,
                    CLOSE_BUTTON_SIZE, CLOSE_BUTTON_SIZE)
                self._regions.append(Region(RegionKind.CLOSE_BUTTON, close, entry))
                self._regions.append(Region(RegionKind.TAB, place, entry))
                tab = Rectangle(place.left, place.top, close.left - place.left, place.height)
                controls.append(Control(Role.TAB, "New Tab", tab, selected=entry is selected))
                controls.append(Control(Role.BUTTON, "Close tab New Tab", close))
            else:
                self._regions.append(Region(RegionKind.UNDO_ITEM, place, entry))
                controls.append(Control(Role.BUTTON, "Undo", place))

        self._regions.append(Region(RegionKind.PLUS, places[-1]))
        controls.append(Control(Role.BUTTON, "New tab", places[-1]))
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
