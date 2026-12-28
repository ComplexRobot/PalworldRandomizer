from collections.abc import Mapping
from dataclasses import replace

from case_fakes.entry import Entry, open_tabs
from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.focusable import Focusable
from case_fakes.region import Region
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_dates import SimulatedDates
from case_fakes.simulated_dates_layout import SimulatedDatesLayout
from case_fakes.simulated_docks import SimulatedDocks
from case_fakes.simulated_languages import LANGUAGE_NAMES, SimulatedLanguages
from case_fakes.simulated_menu import SimulatedMenu
from case_fakes.simulated_tab import SimulatedTab
from cases.category_cases import BACK, FORWARD, LICENSES, SETUP
from cases.geometry import bottom, contains, intersection, right
from cases.language_cases import LANGUAGE_LABEL
from cases.new_tab_page import FOUND_PAGE, FOUND_PANEL, NEW_TAB, SETTINGS_PAGE
from cases.panel_cases import HIDE_PANEL
from cases.tab_cases import MOVE_RIGHT
from cases.window_button import WindowButton
from cases.window_cases import STRIP_END_NAMES, STRIP_END_SPACE
from cases.window_edge import DOCK_ROWS, UNDOCK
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
# The names of the rows in the menu of a tab, from the top.
MENU_ROWS = (MOVE_RIGHT, *DOCK_ROWS.values(), UNDOCK)
# How far below the top of the window the pages start, whose parts below are measured from the top of the window.
PAGES_TOP = 60
# The height of the strip below the Settings page, over which a message above the page can reach.
PAGE_FOOT = 30
# The label of the search box, and the places of the parts of a page.
SEARCH_NAME = "Search"
SEARCH_BOX = Rectangle(100, 100, 300, 30)
CONTENTS_TOP = 200
PAGE_BUTTON = Rectangle(100, 150, 300, 30)
LANGUAGE_DROPDOWN = Rectangle(300, 100, 150, 30)
# The place of the dates in the window at the start of the Settings page: below the window, so that a case has to
# scroll.
DATES = Point(300, 620)
# The top of the panel in the window, the size of its button and the height of its strip, which is as wide as that
# button.
PANEL_TOP = 100
PANEL_BUTTON_SIZE = 30
PANEL_STRIP_HEIGHT = 300
# The categories in the list of the Settings page, the section of the licenses at its right, and the buttons of back and
# forward above both.
CATEGORIES = {SETUP: Rectangle(0, 100, 100, 30), LICENSES: Rectangle(0, 130, 100, 30)}
LICENSES_SECTION = Rectangle(300, 100, 150, 30)
HISTORY_BUTTONS = {BACK: Rectangle(0, 60, 30, 30), FORWARD: Rectangle(30, 60, 30, 30)}
# The most of its width that a page leaves free at each side of its search box and its button.
NARROW_SIDE = 1 / 4


# The simulated app window's controls and the regions that its input lands on, for one state of the app: the strip's
# entries in rows beside the room of the icon, two trailing buttons, the window buttons when the app draws them, the
# rows of the open language list, MENU_ROWS of the open menu of a tab, and each page that shows with the text box of the
# contents that a case brought into it. The rows of the menu and of the list lie above all, and the entries above the
# buttons, so that they take the input where they overlap.
class SimulatedLayout:
    # Lays the entries out in the window's bounds. The first row ends before the trailing buttons. Of the faults, one
    # ends it at the window's right edge when the entries do not fit, and one moves the trailing buttons into the last
    # row.
    def __init__(self, window: Rectangle, entries: list[Entry], selected: SimulatedTab, focused: Focusable | None,
        window_buttons: bool, languages: SimulatedLanguages, dates: SimulatedDates, menu: SimulatedMenu | None,
        faults: frozenset[Fault], docks: SimulatedDocks) -> None:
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
        entry_controls = self._entries(entries, places, selected, focused)
        header = self._window_buttons(window, button_room) if window_buttons else []
        header += self._trailing_buttons(trailing_left, trailing_top) + language_rows + menu_rows
        tabs = tuple(control for control in entry_controls if control.role == Role.TAB)
        tab_list = Control(Role.TAB_LIST, "Open tabs",
            Rectangle(start, window.top, right(window) - start, strip_height),
            children=(Control(Role.OTHER, "", window, children=tabs),))
        strip_buttons = Control(Role.OTHER, tab_list.name, Rectangle(start, window.top + strip_height, 0, 0),
            children=tuple(control for control in entry_controls if control.role == Role.BUTTON))
        page_places = docks.places(_below_strip(window), open_tabs(entries))
        page_controls = self._pages(window, page_places, selected, focused, languages, dates)
        self._regions.append(Region(RegionKind.PAGE, window))
        self.root = Control(Role.DOCUMENT, APP_TITLE, window, children=(
            Control(Role.OTHER, "", window, children=(tab_list, strip_buttons, *header)),
            Control(Role.OTHER, "", window, children=page_controls)))

    # The first region under the point, or None outside the window.
    def region_at(self, point: Point) -> Region | None:
        return next((region for region in self._regions if contains(region.area, point)), None)

    # The region of the entry, which the drag moves before or after.
    def entry_region(self, point: Point) -> Region | None:
        region = self.region_at(point)
        return region if region is not None and region.kind in (RegionKind.TAB, RegionKind.UNDO_ITEM,
            RegionKind.PLUS) else None

    # Adds the regions of the pages at their places and returns the controls in them. The focused control, if it is in a
    # page, is in that of the selected tab.
    def _pages(self, window: Rectangle, places: Mapping[SimulatedTab, Rectangle], selected: SimulatedTab,
        focused: Focusable | None, languages: SimulatedLanguages, dates: SimulatedDates) -> tuple[Control, ...]:
        controls: list[Control] = []

        for tab, place in places.items():
            page = Rectangle(place.left, place.top - PAGES_TOP, place.width, window.height)
            focused_here = focused if tab is selected else None
            controls += self._page(page, tab, focused_here, languages, dates)
            controls += self._contents(_in_page(page, SEARCH_BOX), tab, focused_here)
            controls += self._categories(page, tab)
            self._regions.append(Region(RegionKind.PAGE, place, tab))

        return tuple(controls)

    # Adds the regions of the page of the tab and returns their controls: the search box and the button of FOUND_PAGE on
    # the New Tab page, those of the Settings page, and on another page the button that hides its panel or, while it is
    # hidden, its strip.
    def _page(self, page: Rectangle, tab: SimulatedTab, focused: Focusable | None, languages: SimulatedLanguages,
        dates: SimulatedDates) -> tuple[Control, ...]:
        panel = tab.panel
        page = tab.panel_move.page_from_the_panel(page, panel)

        if tab.shows_settings and SETUP not in tab.categories.shown:
            return (Control(Role.OTHER, SETTINGS_PAGE, _settings_area(page)),)

        if tab.shows_settings:
            return (self._settings_page(page, tab, languages, dates),)

        if panel is None:
            search, button = _in_page(page, SEARCH_BOX), _in_page(page, PAGE_BUTTON)
            self._regions.append(Region(RegionKind.SEARCH_BOX, search, tab))
            self._regions.append(Region(RegionKind.PAGE_BUTTON, button, tab))
            is_focused = focused is FocusPlace.SEARCH_BOX
            return (Control(Role.TEXT_BOX, SEARCH_NAME, search, tab.text, tab.caret, is_focused),
                Control(Role.BUTTON, FOUND_PAGE, button))

        place = Rectangle(0, PANEL_TOP, PANEL_BUTTON_SIZE, PANEL_STRIP_HEIGHT) if panel.is_hidden \
            else Rectangle(panel.width - PANEL_BUTTON_SIZE, PANEL_TOP, PANEL_BUTTON_SIZE, PANEL_BUTTON_SIZE)
        area = _inside(page, place)
        self._regions.append(Region(RegionKind.PANEL_BUTTON, area, tab))
        return (Control(Role.BUTTON, FOUND_PANEL if panel.is_hidden else HIDE_PANEL, area,
            focused=focused is FocusPlace.PANEL_BUTTON),)

    # Adds the regions of the list of the categories on the Settings page of the tab, none on another page, and of the
    # buttons of back and forward once they show. Returns their controls and the section of the licenses while it shows.
    def _categories(self, page: Rectangle, tab: SimulatedTab) -> list[Control]:
        if not tab.shows_settings:
            return []

        buttons = [(RegionKind.CATEGORY, name, _inside(page, place)) for name, place in CATEGORIES.items()]

        if tab.categories.has_history:
            buttons += [(RegionKind.HISTORY_BUTTON, name, _inside(page, place))
                for name, place in HISTORY_BUTTONS.items()]

        self._regions.extend(Region(kind, area, tab, name=name) for kind, name, area in buttons)
        section = [Control(Role.OTHER, LICENSES, _inside(page, LICENSES_SECTION))]
        return [*(Control(Role.BUTTON, name, area, focused=name == tab.categories.focused)
            for _, name, area in buttons),
            *(section if LICENSES in tab.categories.shown else [])]

    # Adds the regions of the dropdowns on the Settings page as far as they show, and returns the control of the page
    # with the dropdown of the language and the dates, all as far up as the page is scrolled down.
    def _settings_page(self, page: Rectangle, tab: SimulatedTab, languages: SimulatedLanguages,
        dates: SimulatedDates) -> Control:
        visible = _settings_area(page)
        start = Rectangle(page.left, page.top - tab.settings_down, page.width, page.height)
        dropdown = _in_page(start, LANGUAGE_DROPDOWN)
        dates_layout = SimulatedDatesLayout(dates, Point(start.left + DATES.left, start.top + DATES.top))
        self._regions.append(Region(RegionKind.LANGUAGE_DROPDOWN, intersection(dropdown, visible), tab))
        self._regions.extend(Region(RegionKind.DATE_DROPDOWN, intersection(area, visible), tab, name=label)
            for label, area in dates_layout.dropdown_areas.items())
        language = Control(Role.COMBO_BOX, LANGUAGE_LABEL, dropdown, LANGUAGE_NAMES[languages.in_dropdown],
            focused=languages.marked_choice is not None, expanded=languages.marked_choice is not None)
        return Control(Role.OTHER, SETTINGS_PAGE, visible, children=(language, *dates_layout.controls))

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

    # Adds the regions of the rows of the menu of a tab, none while no menu is open, and returns their controls.
    def _menu_rows(self, menu: SimulatedMenu | None) -> list[Control]:
        if menu is None:
            return []

        areas = list_rows(menu.place.left, menu.place.top, len(MENU_ROWS))
        self._regions.extend(Region(RegionKind.MENU_ROW, area, menu.tab, name=name)
            for name, area in zip(MENU_ROWS, areas))
        return [Control(Role.OTHER, name, area) for name, area in zip(MENU_ROWS, areas)]

    # Adds the region of the contents in the page of the tab, none while no contents show there, and returns the control
    # of their text box, which is as wide as the search box.
    def _contents(self, search: Rectangle, tab: SimulatedTab, focused: Focusable | None) -> list[Control]:
        contents = tab.contents

        if contents is None or not tab.shows_contents:
            return []

        area = Rectangle(search.left, search.top + CONTENTS_TOP, search.width, search.height)
        self._regions.append(Region(RegionKind.CONTENTS, area, tab))
        return [Control(Role.TEXT_BOX, contents.name, area, contents.text, len(contents.text),
            focused is FocusPlace.CONTENTS)]

    # Adds the regions of the rows of the language list, none while it is closed, and returns their controls.
    def _language_rows(self, left: float, top: float, languages: SimulatedLanguages) -> list[Control]:
        if languages.focused_row is None:
            return []

        areas = list_rows(left, top, len(LANGUAGE_NAMES))
        self._regions.extend(Region(RegionKind.LANGUAGE_ROW, area, language=place) for place, area in enumerate(areas))
        return [Control(Role.OTHER, name, area, focused=place == languages.focused_row,
            selected=place == languages.chosen) for place, (name, area) in enumerate(zip(LANGUAGE_NAMES, areas))]

    # Adds the regions of the entries and their close buttons, the plus last, and returns their controls. The control of
    # a tab ends where that of its close button, right after it, starts, while the tab's region is the whole entry.
    def _entries(self, entries: list[Entry], places: list[Rectangle], selected: SimulatedTab,
        focused: Focusable | None) -> list[Control]:
        controls = []

        for entry, place in zip(entries, places):
            if isinstance(entry, SimulatedTab):
                close = Rectangle(right(place) - CLOSE_BUTTON_RIGHT - CLOSE_BUTTON_SIZE, place.top + CLOSE_BUTTON_TOP,
                    CLOSE_BUTTON_SIZE, CLOSE_BUTTON_SIZE)
                self._regions.append(Region(RegionKind.CLOSE_BUTTON, close, entry))
                self._regions.append(Region(RegionKind.TAB, place, entry))
                tab = Rectangle(place.left, place.top, close.left - place.left, place.height)
                controls.append(Control(Role.TAB, NEW_TAB, tab, focused=entry is focused,
                    selected=entry is selected))
                controls.append(Control(Role.BUTTON, f"Close tab {NEW_TAB}", close))
            else:
                self._regions.append(Region(RegionKind.UNDO_ITEM, place, entry))
                controls.append(Control(Role.BUTTON, "Undo", place))

        self._regions.append(Region(RegionKind.PLUS, places[-1]))
        controls.append(Control(Role.BUTTON, "New tab", places[-1], focused=focused is FocusPlace.PLUS))
        return controls


# The areas of the rows of a list, one below the other from the point at the left and the top.
def list_rows(left: float, top: float, count: int) -> list[Rectangle]:
    return [Rectangle(left, top + place * ROW_HEIGHT, LIST_ROW_WIDTH, ROW_HEIGHT) for place in range(count)]


# The part of the window, or of the area of a page, that lies below the tab strip.
def _below_strip(area: Rectangle) -> Rectangle:
    return Rectangle(area.left, area.top + PAGES_TOP, area.width, area.height - PAGES_TOP)


# The part of the area of a page that the Settings page fills: from the tab strip down to PAGE_FOOT.
def _settings_area(page: Rectangle) -> Rectangle:
    below_strip = _below_strip(page)
    return replace(below_strip, height=below_strip.height - PAGE_FOOT)


# The area that lies at the place in the page, whose sides a narrow page leaves nearer to it.
def _in_page(page: Rectangle, place: Rectangle) -> Rectangle:
    side = min(place.left, page.width * NARROW_SIDE)
    return Rectangle(page.left + side, page.top + place.top, min(place.width, page.width - 2 * side), place.height)


# The area that lies at the place in the page, at its full width.
def _inside(page: Rectangle, place: Rectangle) -> Rectangle:
    return Rectangle(page.left + place.left, page.top + place.top, place.width, place.height)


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
