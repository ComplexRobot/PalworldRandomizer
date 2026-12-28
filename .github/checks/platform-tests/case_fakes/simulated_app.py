from collections.abc import Callable, Mapping

from case_fakes.entry import Entry, open_tabs
from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.focusable import Focusable
from case_fakes.region import Region
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_contents import NOTCH_PIXELS, SimulatedContents
from case_fakes.simulated_dates import SimulatedDates
from case_fakes.simulated_docks import SimulatedDocks
from case_fakes.simulated_keys import simulated_shortcuts
from case_fakes.simulated_languages import SimulatedLanguages
from case_fakes.simulated_layout import PAGES_TOP, SEARCH_NAME, SimulatedLayout
from case_fakes.simulated_menu import SimulatedMenu
from case_fakes.simulated_panel import SimulatedPanel
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_tab_drag import SimulatedTabDrag
from case_fakes.simulated_undo_item import SimulatedUndoItem
from cases.category_cases import BACK, FORWARD
from cases.contents_state import ContentsState
from cases.drag_kind import DragKind
from cases.geometry import bottom, contains, right
from cases.operating_system import OperatingSystem
from cases.panel_cases import SPACE
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import TAB_MODIFIERS
from cases.tab_cases import MOVE_RIGHT
from cases.target_profile import TargetProfile
from cases.window_edge import DOCK_ROWS, UNDOCK, WindowEdge
from driver.app_process import AppProcess
from driver.app_window_reader import AppWindowReader
from driver.clock import Clock
from driver.control import Control
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.show_state import ShowState
from driver.window_state import WindowState
from fakes.controls import APP_TITLE

BOUNDS = Rectangle(100, 100, 800, 600)
# How far from an edge of the pages a release still docks the dragged tab there.
EDGE_DEPTH = 96
# How far down the matching fault opens the Settings page, which leaves the order of dates behind the strip.
SETTINGS_DOWN = 600
LATE_SECONDS = 0.5
MODIFIERS = frozenset({Key.CONTROL, Key.SHIFT, Key.ALT, Key.COMMAND})

# The regions in a page, a click on which brings the page into use.
PAGE_KINDS = frozenset({RegionKind.SEARCH_BOX, RegionKind.CONTENTS, RegionKind.PAGE_BUTTON, RegionKind.PANEL_BUTTON,
    RegionKind.PAGE})

# The controls that keep the focus when a click lands on something that takes none.
KEPT_FOCUS = frozenset({FocusPlace.SEARCH_BOX, FocusPlace.CONTENTS, FocusPlace.PANEL_BUTTON})


# The app as it is meant to behave, in one object that is all four services of a Target: real input lands where the
# pointer is, keys go to the control with the focus unless a shortcut takes them, and every read reports the state at
# once. Each fault in faults changes one behavior. A late reaction waits on the clock. Its window keeps its place and
# state, which the live tests of the desktop app cover.
class SimulatedApp(InputDevice, ControlReader, AppWindowReader, AppProcess):
    # Behaves as the app on the target of the profile, and draws window buttons in the desktop app.
    def __init__(self, profile: TargetProfile, clock: Clock, faults: frozenset[Fault]) -> None:
        self._system = profile.operating_system
        self._clock = clock
        self._faults = faults
        self._draws_window_buttons = profile.is_desktop or Fault.BROWSER_DRAWS_WINDOW_BUTTONS in faults
        self._refuses_text = Fault.SEARCH_BOX_REFUSES_A_DROPPED_TEXT in faults or (profile.is_desktop
            and profile.operating_system is not OperatingSystem.LINUX
            and Fault.HOST_LEAVES_A_DROPPED_TEXT_TO_THE_PAGE not in faults)
        self._shortcuts = simulated_shortcuts(profile.operating_system, faults)
        self._running = False
        self._errors: list[str] = []
        self._start_callbacks: list[Callable[[], None]] = []
        self._reset()

    # Starts with one tab whose search box has the keys, the first language, the window in the foreground and no input
    # held.
    def _reset(self) -> None:
        self._selected = SimulatedTab()
        self._entries: list[Entry] = [self._selected]
        self._docks = SimulatedDocks(self._selected)
        self._closed: list[SimulatedUndoItem] = []
        self._focused: Focusable | None = None
        self._marked_text = ""
        self._languages = SimulatedLanguages()
        self._dates = SimulatedDates(self._faults)
        self._menu: SimulatedMenu | None = None
        self._opened_address: str | None = None
        self._foreground = True
        self._shown = True
        self._cover: Rectangle | None = BOUNDS if Fault.ANOTHER_WINDOW_COVERS_THE_APP in self._faults else None
        self._pointer = Point(0, 0)
        self._held_keys: set[Key | str] = set()
        self._tab_drag = SimulatedTabDrag(self._faults)
        self.canceled_key = False
        self._late_tab_at: float | None = None

        if Fault.START_LEAVES_THE_KEYS_OUTSIDE not in self._faults:
            self._give_focus(FocusPlace.SEARCH_BOX)

    # Calls the callback at each start of the app.
    def when_started(self, callback: Callable[[], None]) -> None:
        self._start_callbacks.append(callback)

    # AppProcess: starts the app afresh.
    def start(self) -> None:
        self._reset()
        self._errors = []
        self._running = True

        for callback in self._start_callbacks:
            callback()

    # Loads the page again, as the reload key of its browser does: the app starts afresh with the chosen language and
    # the settings about dates that it saved.
    def reload(self) -> None:
        chosen, dates = self._languages.chosen, self._dates.restarted()
        self._reset()
        self._dates = dates

        if Fault.RELOAD_FORGETS_THE_LANGUAGE not in self._faults:
            self._languages.choose(chosen)

    # AppProcess: whether the app runs.
    def is_running(self) -> bool:
        return self._running

    # AppProcess: the errors the app reported.
    def new_errors(self) -> tuple[str, ...]:
        return tuple(self._errors)

    # AppProcess: the app's output.
    def logs(self) -> Mapping[str, str]:
        return {"simulated app": f"{len(self._entries)} entries"}

    # AppProcess: stops the app.
    def stop(self) -> None:
        self._running = False

    # ControlReader: the window's controls now, or the page of the opened address that replaced the app.
    def read_controls(self) -> Control:
        self._catch_up()

        if self._opened_address is not None:
            text = Control(Role.OTHER, self._opened_address, BOUNDS)
            return Control(Role.DOCUMENT, self._opened_address, BOUNDS, children=(text,))

        return self._layout().root

    # WindowReader: the window's state now.
    def read_window(self) -> WindowState:
        return WindowState(APP_TITLE, BOUNDS, True, self._foreground, ShowState.NORMAL)

    # AppWindowReader: whether the other window does not lie over the point.
    def takes_pointer_at(self, point: Point) -> bool:
        return self._cover is None or not contains(self._cover, point)

    # Opens another window over the area, which takes the foreground.
    def cover(self, area: Rectangle) -> None:
        self._cover = area
        self._foreground = False

    # Whether the page has the keyboard focus.
    @property
    def has_focus(self) -> bool:
        return self._foreground and self._shown

    # Gives the keyboard focus away, as the page does when its browser opens or shows another of its own tabs.
    def lose_focus(self) -> None:
        self._shown = False

    # Closes the other window, which gives the foreground back.
    def uncover(self) -> None:
        self._cover = None
        self._foreground = True

    # Takes the value of the kind that a user drops at the point: the search box takes a text, unless the host keeps it
    # from the page, and nothing else happens.
    def take_drop(self, kind: DragKind, value: str, point: Point) -> None:
        region = self._layout().region_at(point)
        on_search_box = region is not None and region.kind == RegionKind.SEARCH_BOX

        match kind:
            case DragKind.TEXT if on_search_box and not self._refuses_text:
                self._insert(value)
            case DragKind.ADDRESS if on_search_box and Fault.DROPPED_ADDRESS_GOES_INTO_THE_SEARCH_BOX in self._faults:
                self._insert(value)
            case DragKind.ADDRESS if Fault.DROPPED_ADDRESS_REPLACES_THE_APP in self._faults:
                self._opened_address = value

    # Brings contents of the name into the page of the selected tab or into its panel, in a box that grows with its
    # width if asked.
    def bring_contents(self, name: str, grows: bool, is_in_panel: bool) -> None:
        self._selected.take_contents(SimulatedContents(name, grows, is_in_panel))

    # The state of the contents of the name, in whichever tab they are. It names the search box while no control has the
    # focus.
    def contents_state(self, name: str) -> ContentsState:
        tab, contents = next((entry, entry.contents) for entry in self._entries if isinstance(entry, SimulatedTab)
            and entry.contents is not None and entry.contents.name == name)
        focused = next((control.name for control in self.read_controls().walk() if control.focused), SEARCH_NAME)
        is_page_shown = tab is self._selected or self._docks.shows(tab, open_tabs(self._entries))
        return ContentsState(is_page_shown and tab.shows_contents, contents.text, contents.selected, 0, contents.down,
            focused)

    # InputDevice: moves the pointer, which moves a dragged tab.
    def move_pointer(self, point: Point) -> None:
        self._pointer = point
        self._tab_drag.follow(point)

        if Fault.DRAG_MOVES_NOTHING in self._faults:
            return

        if self._is_over_pages():
            self._tab_drag.put_back(self._entries)
        else:
            self._tab_drag.move(self._entries, self._layout().entry_region(point), point)

    # InputDevice: clicks count times where the pointer is. A click that closed a tab is the last one of a double click,
    # and a right click opens the menu of the tab under it. Each other click closes an open menu. A click takes the
    # focus from each control that is none of KEPT_FOCUS.
    def click(self, button: MouseButton, count: int) -> None:
        if self._covered():
            return

        if self._focused not in KEPT_FOCUS:
            self._give_focus(None)

        if self._is_right_click(button):
            self._open_menu(self._region())
            return

        for _ in range(count):
            region = self._region()
            self._menu = None
            self._click_once(button, region)

            if (region is not None and region.kind == RegionKind.CLOSE_BUTTON
                and Fault.DOUBLE_CLICK_ON_AN_X_HITS_THE_NEXT_TAB not in self._faults):
                return

    # InputDevice: presses the button where the pointer is: on a tab it selects the tab and may start a drag.
    def press_button(self, button: MouseButton) -> None:
        region = self._region()

        if self._covered() or button != MouseButton.LEFT or region is None:
            return

        if region.kind == RegionKind.TAB and isinstance(region.item, SimulatedTab):
            self._click_tab(region.item)
            self._tab_drag.press(region.item, self._entries.index(region.item), self._pointer)

    # InputDevice: releases the button, which ends a drag.
    def release_button(self, button: MouseButton) -> None:
        self._drop_tab()

        if not (self._covered() and Fault.DRAG_SURVIVES_A_RELEASE_OVER_ANOTHER_WINDOW in self._faults):
            self._tab_drag.release()

    # InputDevice: turns the wheel where the pointer is, which scrolls the contents that a case brought into the page,
    # or the Settings page unless the matching fault is planted.
    def turn_wheel(self, notches: int) -> None:
        region = self._region()

        if region is None or not isinstance(region.item, SimulatedTab):
            return

        tab = region.item

        if region.kind == RegionKind.CONTENTS and tab.contents is not None:
            tab.contents.scroll(notches)
        elif (region.kind == RegionKind.PAGE and tab.shows_settings
            and Fault.WHEEL_LEAVES_THE_SETTINGS_PAGE not in self._faults):
            tab.settings_down += notches * NOTCH_PIXELS

    # InputDevice: presses the key, which runs a shortcut, moves the keys in the open language list, marks the text of
    # the search box, moves the caret, selects in the contents of the page, presses the button of a panel, marks or
    # takes a choice of the open dropdown or types into the focused text box. Notes in canceled_key whether the app
    # canceled the key's default action: it does for each of its shortcuts but back and forward, which the cases that
    # read this press while no page has a history.
    def press_key(self, key: Key | str) -> None:
        self.canceled_key = False

        if not self.has_focus:
            return

        self._held_keys.add(key)

        if key in MODIFIERS:
            return

        modifiers = self._held_modifiers
        shortcut = None if Fault.SHORTCUTS_DO_NOTHING in self._faults else self._shortcuts.get((modifiers, key))

        if shortcut is not None:
            self.canceled_key = (shortcut[0] not in (ShortcutAction.BACK, ShortcutAction.FORWARD)
                and Fault.SHORTCUTS_KEEP_THEIR_DEFAULT not in self._faults)
            self._run(*shortcut)

            if Fault.SHORTCUT_TYPES_ITS_CHARACTER in self._faults and isinstance(key, str):
                self._insert(key)
        elif key == Key.ESCAPE:
            self._menu = None
        elif key == Key.ENTER:
            self._choose_marked_language()
            self._dates.press_enter()
        elif key == Key.TAB:
            self._press_tab(Key.SHIFT in modifiers)
        elif key == "a" and modifiers == {TAB_MODIFIERS[self._system]}:
            self._mark_text()
            self._dates.mark_all()
        elif key in (Key.LEFT, Key.RIGHT):
            self._move_caret(key, modifiers)
        elif key == SPACE and self._selected.panel is not None:
            self._press_space(self._selected.panel)
        elif isinstance(key, str) and self._languages.marked_choice is not None:
            self._languages.mark(key)
        elif isinstance(key, str) and self._dates.marked is not None:
            self._dates.mark(key)
        elif isinstance(key, str) and (not modifiers & {Key.CONTROL, Key.COMMAND} or Key.ALT in modifiers):
            self._insert(key.upper() if Key.SHIFT in modifiers else key)

    # InputDevice: releases the key.
    def release_key(self, key: Key | str) -> None:
        self._held_keys.discard(key)

    # InputDevice: types the text into the focused text box.
    def type_text(self, text: str) -> None:
        if self.has_focus:
            self._insert(text)
            self._dates.type_text(text)

    # The held keys that change what another key does.
    @property
    def _held_modifiers(self) -> frozenset[Key]:
        return frozenset(held for held in self._held_keys if isinstance(held, Key) and held in MODIFIERS)

    # Adds the late second tab once its time came.
    def _catch_up(self) -> None:
        if self._late_tab_at is not None and self._clock.now() >= self._late_tab_at:
            self._late_tab_at = None
            self._add_tab(False)

    # The layout of the current state.
    def _layout(self) -> SimulatedLayout:
        return SimulatedLayout(BOUNDS, self._entries, self._selected, self._focused, self._draws_window_buttons,
            self._languages, self._dates, self._menu, self._faults, self._docks)

    # The region under the pointer.
    def _region(self) -> Region | None:
        return self._layout().region_at(self._pointer)

    # Whether the other window lies under the pointer.
    def _covered(self) -> bool:
        return not self.takes_pointer_at(self._pointer)

    # Whether a click of the button is a right click: on a Mac, one of the left button is too while Control is held,
    # unless the matching fault is planted.
    def _is_right_click(self, button: MouseButton) -> bool:
        return button == MouseButton.RIGHT or (self._system == OperatingSystem.MACOS and button == MouseButton.LEFT
            and Key.CONTROL in self._held_keys
            and Fault.MAC_TAKES_A_CONTROL_CLICK_FOR_A_LEFT_CLICK not in self._faults)

    # Opens the menu of the tab that the region belongs to, at the pointer.
    def _open_menu(self, region: Region | None) -> None:
        if (region is not None and isinstance(region.item, SimulatedTab)
            and region.kind in (RegionKind.TAB, RegionKind.CLOSE_BUTTON)
            and Fault.MENU_CLOSES_AT_THE_RELEASE not in self._faults):
            self._menu = SimulatedMenu(region.item, self._pointer)

    # Acts on one click of the button on the region.
    def _click_once(self, button: MouseButton, region: Region | None) -> None:
        if region is None or not self._bring_into_use(region):
            return

        if button == MouseButton.MIDDLE:
            self._middle_click(region)
        else:
            self._left_click(region)

    # Acts on a middle click on the region: it closes a tab, and on Linux it pastes the marked text into the search box.
    def _middle_click(self, region: Region) -> None:
        match region.kind, region.item:
            case RegionKind.TAB, SimulatedTab() as tab:
                self._close(tab, Fault.MIDDLE_CLICK_LEAVES_NO_UNDO_ITEM in self._faults)

                if Fault.UNCAUGHT_ERROR_ON_A_MIDDLE_CLICK in self._faults:
                    self._errors.append("NullReferenceException in the strip")

                if Fault.MIDDLE_CLICK_PASTES_THE_MARKED_TEXT in self._faults:
                    self._insert(self._marked_text)
            case RegionKind.SEARCH_BOX, _ if self._system == OperatingSystem.LINUX:
                self._focus_search_box()
                self._insert(self._marked_text)

    # Acts on a left click on the region.
    def _left_click(self, region: Region) -> None:
        match region.kind, region.item:
            case RegionKind.CLOSE_BUTTON, SimulatedTab() as tab:
                if Fault.CLOSE_BUTTON_DOES_NOTHING not in self._faults:
                    self._close(tab, False)
            case RegionKind.TAB, SimulatedTab() as tab:
                self._click_tab(tab)
            case RegionKind.MENU_ROW, SimulatedTab() as tab:
                self._pick_row(region.row, tab)
            case RegionKind.UNDO_ITEM, SimulatedUndoItem() as undo_item:
                self._restore(undo_item)
            case RegionKind.PLUS, _:
                self._add_tab(Fault.PLUS_LEAVES_THE_SELECTION not in self._faults)

                if Fault.PLUS_ADDS_A_LATE_SECOND_TAB in self._faults:
                    self._late_tab_at = self._clock.now() + LATE_SECONDS
            case RegionKind.SEARCH_BOX, _:
                self._focus_search_box()
            case RegionKind.CONTENTS, _:
                self._give_focus(FocusPlace.CONTENTS)
            case RegionKind.PAGE_BUTTON, _:
                self._give_focus(None)
                self._selected.open_panel_page()
            case RegionKind.PANEL_BUTTON, _ if self._selected.panel is not None:
                self._press_panel_button(self._selected.panel, Fault.CLICK_LEAVES_THE_PANEL_HIDDEN)
            case RegionKind.SETTINGS_BUTTON, _:
                self._add_tab(True, shows_settings=True)
            case RegionKind.CATEGORY, SimulatedTab() as tab:
                if Fault.CATEGORY_OPENS_NOTHING not in self._faults:
                    tab.categories.open(region.row)
            case RegionKind.HISTORY_BUTTON, SimulatedTab() as tab:
                tab.categories.click(region.row, self._faults)
            case RegionKind.DROPDOWN, _:
                self._open_dropdown()
            case RegionKind.DATE_DROPDOWN, _:
                self._dates.open_dropdown(self._pointer.left - region.area.left)
            case RegionKind.LANGUAGE_BUTTON, _:
                self._give_focus(None)
                self._languages.open()
            case RegionKind.LANGUAGE_ROW, _ if region.language is not None:
                self._choose_in_list(region.language)

    # Opens the dropdown of the language. Of the faults, one leaves it shut, and one makes it take the last language at
    # once.
    def _open_dropdown(self) -> None:
        if Fault.DROPDOWN_STAYS_SHUT in self._faults:
            return

        self._languages.open_dropdown()

        if Fault.DROPDOWN_CHANGES_AT_THE_CLICK in self._faults:
            self._languages.in_dropdown = -1

    # Chooses the marked language of the open dropdown and closes it. Of the faults, one leaves it open, one chooses
    # nothing, and one leaves the language list as it was.
    def _choose_marked_language(self) -> None:
        languages = self._languages
        before, marked = languages.chosen, languages.marked_choice

        if Fault.DROPDOWN_STAYS_OPEN not in self._faults:
            languages.marked_choice = None

        if marked is None or Fault.DROPDOWN_CHOOSES_NOTHING in self._faults:
            return

        languages.choose(marked)

        if Fault.LANGUAGE_LIST_IGNORES_THE_DROPDOWN in self._faults:
            languages.chosen = before

    # Chooses the language at the place in the language list, which one fault leaves out of the dropdown.
    def _choose_in_list(self, place: int) -> None:
        before = self._languages.in_dropdown
        self._languages.choose(place)

        if Fault.DROPDOWN_IGNORES_THE_LANGUAGE_LIST in self._faults:
            self._languages.in_dropdown = before

    # Brings the page into use when the region is a part of a page. A click beside every control of the page takes
    # the focus away. Returns False when the matching fault keeps the click from the page.
    def _bring_into_use(self, region: Region) -> bool:
        tab = region.item

        if region.kind not in PAGE_KINDS or not isinstance(tab, SimulatedTab):
            return True

        if tab is not self._selected:
            if Fault.CLICK_IN_A_PAGE_LEAVES_THE_OTHER_IN_USE in self._faults:
                return False

            self._select(tab)

        if region.kind == RegionKind.PAGE:
            self._give_focus(None)

        return True

    # Picks the row in the menu of the tab: it moves the tab to the right, docks it or brings it back to the middle.
    def _pick_row(self, row: str, tab: SimulatedTab) -> None:
        edge = next((edge for edge, name in DOCK_ROWS.items() if name == row), None)

        if edge is not None:
            self._dock(tab, edge)
        elif row == UNDOCK:
            self._undock(tab)
        elif row == MOVE_RIGHT and Fault.MENU_MOVES_NOTHING not in self._faults:
            place = self._entries.index(tab)
            self._entries.remove(tab)
            self._entries.insert(place + 1, tab)

    # Docks the tab at the edge and leaves the page in use as it is. Of the faults, one docks no tab, one docks each at
    # the top edge, one takes the text from the page and one scrolls the contents of a case back to their top.
    def _dock(self, tab: SimulatedTab, edge: WindowEdge) -> None:
        if Fault.DOCK_ROW_DOES_NOTHING in self._faults:
            return

        if Fault.DOCKED_PAGE_LOSES_THE_TYPED_TEXT in self._faults:
            tab.lose_text()

        if tab.contents is not None:
            tab.contents.lose(self._faults, Fault.DOCKED_PAGE_LOSES_THE_SCROLL_POSITION)

        self._docks.dock(tab, WindowEdge.TOP if Fault.TAB_DOCKS_AT_THE_TOP in self._faults else edge)
        self._fill_middle(self._entries.index(tab) + 1)

    # Brings the tab back to the middle and into use. Of the faults, one takes the selection from the contents of a
    # case, and one leaves the page in use as it is.
    def _undock(self, tab: SimulatedTab) -> None:
        self._docks.undock(tab)

        if tab.contents is not None:
            tab.contents.lose(self._faults, Fault.UNDOCKED_PAGE_LOSES_THE_SELECTED_TEXT)

        if Fault.UNDOCKED_TAB_STAYS_BEHIND not in self._faults:
            self._select(tab)

    # Adds a tab at the place among the entries when every open tab is docked, so that the middle shows a page.
    def _fill_middle(self, place: int) -> None:
        if self._docks.middle(open_tabs(self._entries)) is None:
            tab = SimulatedTab()
            self._entries.insert(place, tab)
            self._docks.add(tab)

    # Gives the focus to the control, or to none, and takes it from the one that had it. Its page remembers a text box.
    def _give_focus(self, focused: Focusable | None) -> None:
        self._focused = focused

        if isinstance(focused, FocusPlace):
            self._selected.note_focus(focused)

    # Presses the button or the strip of the panel when it has the focus.
    def _press_space(self, panel: SimulatedPanel) -> None:
        if self._focused is FocusPlace.PANEL_BUTTON:
            self._press_panel_button(panel, Fault.SPACE_LEAVES_THE_PANEL_HIDDEN)

    # Hides the panel or opens it again, unless the fault or another one keeps it as it is, and gives the focus to what
    # then stands in its place.
    def _press_panel_button(self, panel: SimulatedPanel, fault: Fault) -> None:
        if panel.toggle(self._faults, fault):
            self._give_focus(self._focus_in_panel(panel))

    # What gets the focus once the panel hid or opened: the contents in an open panel if they were the last text box
    # with the focus, else the button of the panel or its strip. The matching fault gives the strip none.
    def _focus_in_panel(self, panel: SimulatedPanel) -> FocusPlace | None:
        if panel.is_hidden and Fault.HIDDEN_PANEL_LEAVES_THE_KEYS_OUTSIDE in self._faults:
            return None

        tab = self._selected
        holds_contents = tab.contents is not None and tab.contents.is_in_panel and not panel.is_hidden
        return FocusPlace.CONTENTS if holds_contents and tab.last_text_box is FocusPlace.CONTENTS \
            else FocusPlace.PANEL_BUTTON

    # Gives the search box the focus, with the caret after its text.
    def _focus_search_box(self) -> None:
        self._give_focus(FocusPlace.SEARCH_BOX)
        self._selected.caret = len(self._selected.text)

    # The contents of the page of the selected tab while their text box has the focus, else None.
    def _focused_contents(self) -> SimulatedContents | None:
        return self._selected.contents if self._focused is FocusPlace.CONTENTS else None

    # Selects the clicked tab, unless the matching fault leaves the selection.
    def _click_tab(self, tab: SimulatedTab) -> None:
        if Fault.CLICK_SELECTS_NOTHING not in self._faults:
            self._select(tab)

    # Selects the tab and gives the focus to its page. The matching faults take from the contents of a tab that was not
    # selected.
    def _select(self, tab: SimulatedTab) -> None:
        self._docks.use(tab)

        if tab is not self._selected and tab.contents is not None:
            tab.contents.lose(self._faults, Fault.SHOWN_PAGE_LOSES_THE_TYPED_TEXT,
                Fault.SHOWN_PAGE_LOSES_THE_SELECTED_TEXT, Fault.SHOWN_PAGE_LOSES_THE_SCROLL_POSITION)

        self._selected = tab
        self._give_focus(self._focus_in_page(tab))

    # What gets the focus in the page of the tab: the contents if they were the last text box with the focus and show,
    # else the search box of a New Tab page with the caret where the user left it. Of the faults, one leaves out the
    # contents, and one the search box.
    def _focus_in_page(self, tab: SimulatedTab) -> FocusPlace | None:
        if (tab.last_text_box is FocusPlace.CONTENTS and tab.shows_contents
            and Fault.SHOWN_PAGE_LOSES_THE_FOCUS not in self._faults):
            return FocusPlace.CONTENTS

        gives_search_box = tab.shows_new_tab_page and Fault.SHOWN_TAB_LEAVES_THE_KEYS_OUTSIDE not in self._faults
        return FocusPlace.SEARCH_BOX if gives_search_box else None

    # Adds a tab after the last entry, selected when select is set, with the Settings page when shows_settings is.
    def _add_tab(self, select: bool, shows_settings: bool = False) -> None:
        is_down = shows_settings and Fault.SETTINGS_PAGE_OPENS_SCROLLED_DOWN in self._faults
        tab = SimulatedTab(shows_settings=shows_settings, settings_down=SETTINGS_DOWN if is_down else 0)
        self._entries.append(tab)
        self._docks.add(tab)

        if select:
            self._select(tab)

    # Closes the tab: an Undo item takes its place, or nothing when drop is set. When it was selected, another one is.
    def _close(self, tab: SimulatedTab, drop: bool) -> None:
        index = self._entries.index(tab)
        next_tab = self._tab_after_closing(tab)
        undo_item = SimulatedUndoItem(tab)
        self._entries[index:index + 1] = [] if drop else [undo_item]
        self._closed.append(undo_item)

        if tab is not self._selected:
            self._go_on_without(index + 1)
        elif next_tab is None:
            self._add_tab(True)
        else:
            self._select(next_tab)

    # Fills the middle after a tab that was not selected closed before the place among the entries. The page in use
    # keeps the focus where it is, unless the matching fault moves it to its search box.
    def _go_on_without(self, place: int) -> None:
        self._fill_middle(place)

        if Fault.CLOSED_TAB_MOVES_THE_FOCUS in self._faults:
            self._focus_search_box()

    # The tab that is selected once the selected tab closes. After a docked tab, that is the one in the middle. After
    # another one, it is the first tab to its right that is not docked, else such a tab to its left, else none. The
    # matching fault prefers the left.
    def _tab_after_closing(self, tab: SimulatedTab) -> SimulatedTab | None:
        tabs = open_tabs(self._entries)

        if self._docks.edge_of(tab) is not None:
            return self._docks.middle(tabs)

        place = tabs.index(tab)
        before, after = ([other for other in side if self._docks.edge_of(other) is None]
            for side in (reversed(tabs[:place]), tabs[place + 1:]))
        order = [*before, *after] if Fault.CLOSE_SELECTS_THE_TAB_TO_THE_LEFT in self._faults else [*after, *before]
        return order[0] if order else None

    # Brings back the Undo item's tab in its place and selects it.
    def _restore(self, undo_item: SimulatedUndoItem) -> None:
        tab = SimulatedTab() if Fault.UNDO_BRINGS_BACK_A_NEW_TAB in self._faults else undo_item.tab
        index = self._entries.index(undo_item)

        if Fault.UNDO_PUTS_THE_TAB_LAST in self._faults:
            del self._entries[index]
            self._entries.append(tab)
        else:
            self._entries[index] = tab

        self._select(tab)

    # Runs the shortcut's action.
    def _run(self, action: ShortcutAction, number: int | None) -> None:
        tabs = open_tabs(self._entries)

        match action:
            case ShortcutAction.NEW_TAB if Fault.EXITS_ON_A_NEW_TAB_KEY in self._faults:
                self._running = False
            case ShortcutAction.NEW_TAB:
                self._add_tab(True)
            case ShortcutAction.CLOSE_TAB:
                self._close(self._selected, False)
            case ShortcutAction.RESTORE_TAB:
                waiting = [undo_item for undo_item in self._closed if undo_item in self._entries]

                if waiting:
                    self._restore(waiting[-1])
            case ShortcutAction.SELECT_TAB if number == 9 and Fault.NINTH_DIGIT_SELECTS_THE_LAST_TAB in self._faults:
                self._select(tabs[-1])
            case ShortcutAction.SELECT_TAB if number is not None and number <= len(tabs):
                self._select(tabs[number - 1])
            case ShortcutAction.NEXT_TAB:
                self._cycle(tabs, 1)
            case ShortcutAction.PREVIOUS_TAB:
                self._cycle(tabs, -1)
            case ShortcutAction.BACK | ShortcutAction.FORWARD if Fault.HISTORY_KEY_MOVES_THE_CARET in self._faults:
                self._selected.caret = 0
            case ShortcutAction.BACK | ShortcutAction.FORWARD:
                self._go_through_categories(BACK if action is ShortcutAction.BACK else FORWARD)

    # Goes through the opened categories of the page in use as the button of the name does. The matching fault takes the
    # page in the middle instead.
    def _go_through_categories(self, button: str) -> None:
        tab = self._selected

        if Fault.SHORTCUT_GOES_BACK_IN_THE_MIDDLE in self._faults:
            tab = self._docks.middle(open_tabs(self._entries)) or tab

        tab.categories.press_shortcut(button, self._faults)

    # Selects the tab one step on from the selected one, after the last the first and before the first the last. The
    # matching faults step the other way or stop at both ends.
    def _cycle(self, tabs: list[SimulatedTab], step: int) -> None:
        direction = -1 if Fault.NEXT_AND_PREVIOUS_TAB_ARE_SWAPPED in self._faults else 1
        place = tabs.index(self._selected) + direction * step

        if 0 <= place < len(tabs) or Fault.NEXT_TAB_STOPS_AT_THE_LAST not in self._faults:
            self._select(tabs[place % len(tabs)])

    # Moves the keys as the Tab key does: in the open language list, else to the next text box of the Settings page.
    def _press_tab(self, back: bool) -> None:
        if self._languages.focused_row is None and self._selected.shows_settings:
            self._dates.move_on()
        else:
            self._leave_language_row(back)

    # Moves the keys from their row in the open language list to the next one, or to the one before when back is set.
    # The matching fault moves them back out of the list, into the search box, and closes it.
    def _leave_language_row(self, back: bool) -> None:
        if back and Fault.SHIFT_TAB_LEAVES_THE_LANGUAGE_LIST in self._faults:
            self._languages.close()
            self._give_focus(FocusPlace.SEARCH_BOX)
        else:
            self._languages.move(-1 if back else 1)

    # Marks the text of the search box, which a middle click on Linux pastes unless the matching fault is planted.
    def _mark_text(self) -> None:
        if Fault.MARKED_TEXT_CANNOT_BE_PASTED not in self._faults:
            self._marked_text = self._selected.text

    # Moves the caret of the focused search box: by a word with Option on the Mac, by a character with no modifier. In
    # the focused contents of the page, Shift+Left selects one more character.
    def _move_caret(self, key: Key, modifiers: frozenset[Key]) -> None:
        tab = self._selected
        contents = self._focused_contents()

        if contents is not None and key == Key.LEFT and modifiers == {Key.SHIFT}:
            contents.select_left()

        if self._focused is not FocusPlace.SEARCH_BOX:
            return

        step = -1 if key == Key.LEFT else 1

        if modifiers == {Key.ALT} and self._system == OperatingSystem.MACOS:
            tab.caret = tab.caret + step if Fault.WORD_MOVES_BY_ONE_CHARACTER in self._faults \
                else _word_edge(tab.text, tab.caret, step)
        elif not modifiers:
            tab.caret = min(max(tab.caret + step, 0), len(tab.text))

    # Types the text into the focused contents of the page, or into the focused search box at the caret or, under the
    # matching fault, at the end.
    def _insert(self, text: str) -> None:
        contents = self._focused_contents()

        if contents is not None:
            contents.type_text(text)

        if self._focused is not FocusPlace.SEARCH_BOX:
            return

        tab = self._selected
        at = len(tab.text) if Fault.TYPING_IGNORES_THE_CARET in self._faults else tab.caret
        tab.text = tab.text[:at] + text + tab.text[at:]
        tab.caret = at + len(text)

    # Whether the pointer lies on a page, and not on the strip or outside the window.
    def _is_over_pages(self) -> bool:
        region = self._region()
        return region is not None and region.kind in PAGE_KINDS and isinstance(region.item, SimulatedTab)

    # The edge of the pages nearest to the pointer, or None when each is farther away than EDGE_DEPTH.
    def _edge_at_pointer(self) -> WindowEdge | None:
        left, top = self._pointer.left, self._pointer.top
        distances = {WindowEdge.LEFT: left - BOUNDS.left, WindowEdge.RIGHT: right(BOUNDS) - left,
            WindowEdge.TOP: top - BOUNDS.top - PAGES_TOP, WindowEdge.BOTTOM: bottom(BOUNDS) - top}
        edge = min(distances, key=lambda nearest: distances[nearest])
        return edge if distances[edge] < EDGE_DEPTH else None

    # Docks a tab dragged over the pages at the edge near the pointer, or brings it back to the middle away from the
    # edges. Of the faults, one docks nothing, one docks at the right instead, one takes the focus from the docked page
    # and one leaves a docked tab at its edge.
    def _drop_tab(self) -> None:
        tab, edge = self._tab_drag.tab, self._edge_at_pointer()

        if tab is None or self._covered() or not self._is_over_pages():
            return

        if edge is None and Fault.RELEASE_OVER_THE_MIDDLE_LEAVES_THE_TAB_DOCKED not in self._faults:
            self._undock(tab)
        elif edge is not None and Fault.RELEASE_AT_AN_EDGE_DOCKS_NOTHING not in self._faults:
            self._dock(tab, WindowEdge.RIGHT if Fault.TAB_DOCKS_AT_THE_OTHER_EDGE in self._faults else edge)

            if Fault.DOCKED_PAGE_LOSES_THE_KEYS in self._faults:
                self._give_focus(None)


# The caret's place after a move by a word from the caret in the step's direction: past the spaces, then to the edge
# of the word.
def _word_edge(text: str, caret: int, step: int) -> int:
    # Whether a character of the text stands at the place.
    def inside(place: int) -> bool:
        return 0 <= place < len(text)

    place = caret if step > 0 else caret - 1

    while inside(place) and text[place] == " ":
        place += step

    while inside(place) and text[place] != " ":
        place += step

    return place if step > 0 else place + 1
