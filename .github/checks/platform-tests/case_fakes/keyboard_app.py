from collections.abc import Sequence
from dataclasses import replace

from case_fakes.docking_app import DockingApp
from case_fakes.entry import open_tabs
from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.focusable import Focusable
from case_fakes.page_border_app import KEY_DISTANCES, border_area
from case_fakes.simulated_app import BOUNDS
from case_fakes.simulated_layout import MENU_ROWS, PAGES_TOP, list_rows
from case_fakes.simulated_menu import SimulatedMenu
from case_fakes.simulated_tab import SimulatedTab
from cases.browser import Browser
from cases.docking_keys_cases import LEFT_EDGE, MAC_MENU_KEYS, MENU_KEYS, RIGHT_EDGE
from cases.geometry import bottom, right
from cases.new_tab_page import FOUND_PANEL
from cases.operating_system import OperatingSystem
from cases.target_profile import TargetProfile
from driver.clock import Clock
from driver.control import Control
from driver.key import Key
from driver.point import Point
from driver.role import Role

# The rows of the menu that moves the panel.
PLACE_ROWS = (LEFT_EDGE, RIGHT_EDGE)

# The keys whose own action in the browser the app cancels when it acts on them, which would scroll the page.
CANCELED_KEYS = frozenset({Key.DOWN, Key.LEFT, Key.RIGHT})


# The simulated app with the keys that go from control to control: Tab through the strip and the page, the arrow keys
# from tab to tab, in a menu and in the border beside the panel, and the keys that open and pick.
class KeyboardApp(DockingApp):
    # Starts the app of the profile, whose browser decides which controls the Tab key goes to.
    def __init__(self, profile: TargetProfile, clock: Clock, faults: frozenset[Fault]) -> None:
        super().__init__(profile, clock, faults)
        self._browser = profile.browser

    # Starts with no menu that a key opened. Its rows and the place of the one with the focus count only while a row has
    # the focus.
    def _reset(self) -> None:
        super()._reset()
        self._rows: tuple[str, ...] = ()
        self._row = 0

    # ControlReader: the controls of the app with the border beside the panel, the open menu that moves the panel, and
    # the focus on the row of an open menu that has it.
    def read_controls(self) -> Control:
        root = super().read_controls()
        root = replace(root, children=(*root.children, *self._panel_controls()))

        if self._focused is not FocusPlace.MENU_ROW:
            return root

        row = next(control for control in root.walk()
            if control.role is Role.OTHER and control.name == self._rows[self._row])
        return _with_focus(root, row)

    # InputDevice: presses the key. The app keeps each key that goes from control to control or acts on one from the
    # rest of it. It leaves the own action of the browser to Tab, which moves the focus, and to Enter, which clicks a
    # button, but not to the chord with Enter that opens a menu on a Mac.
    def press_key(self, key: Key | str) -> None:
        held = self._held_modifiers

        if self.has_focus and self._acts_on(key, held):
            self.canceled_key = key in CANCELED_KEYS or (key == Key.ENTER and Key.CONTROL in held)
        else:
            super().press_key(key)

    # Acts on the key with the held modifiers, and returns whether the app keeps the key from the rest of it. An open
    # menu keeps every key. SimulatedApp itself moves the focus on Tab in the open language list and on the Settings
    # page.
    def _acts_on(self, key: Key | str, held: frozenset[Key]) -> bool:
        focused = self._focused

        if focused is FocusPlace.MENU_ROW:
            self._press_in_menu(key)
        elif (key == Key.TAB and Key.CONTROL not in held and self._languages.focused_row is None
            and not self._selected.shows_settings):
            self._go_on(Key.SHIFT in held, Key.ALT in held)
        elif isinstance(focused, SimulatedTab) and (*held, key) == self._menu_keys:
            self._open_tab_menu(focused)
        elif isinstance(focused, SimulatedTab) and key == Key.LEFT:
            tabs = open_tabs(self._entries)
            self._give_focus(tabs[tabs.index(focused) - 1])
        elif focused is FocusPlace.PANEL_BORDER and key == Key.RIGHT:
            self._move_border()
        elif focused is FocusPlace.MOVE_BUTTON and key == Key.ENTER:
            self._open_menu_rows(PLACE_ROWS, int(self._selected.panel_move.is_right))
        else:
            return False

        return True

    # The keys that open the menu of a tab, a modifier and a key.
    @property
    def _menu_keys(self) -> tuple[Key | str, ...]:
        return MAC_MENU_KEYS if self._system == OperatingSystem.MACOS else MENU_KEYS

    # Goes to the next stop in the order of the Tab key, or to the one before when back is set, and stays at the last
    # one. While none of the stops has the focus, the way starts between the strip and the page.
    def _go_on(self, back: bool, with_option: bool) -> None:
        strip, page = (self._selected, FocusPlace.PLUS), self._page_stops()
        stops: tuple[Focusable, ...] = (*strip, *page)
        is_at_a_stop = self._focused in stops
        place = stops.index(self._focused) if is_at_a_stop else len(strip)
        ahead: Sequence[Focusable] = stops[:place][::-1] if back else stops[place + is_at_a_stop:]
        reached = [stop for stop in ahead if self._takes_tab(stop, with_option)]

        if reached:
            self._give_focus(reached[0])

    # The stops in the page of the selected tab. The border beside the panel is the end of the page while the panel
    # stands at the left side, and the simulated app has none at the other side.
    def _page_stops(self) -> tuple[FocusPlace, ...]:
        tab = self._selected

        if tab.panel is None:
            return ()

        if tab.panel.is_hidden:
            return (FocusPlace.PANEL_BUTTON,)

        return (FocusPlace.MOVE_BUTTON, FocusPlace.PANEL_BUTTON,
            *(() if tab.panel_move.is_right else (FocusPlace.PANEL_BORDER,)))

    # Whether the Tab key goes to the stop. On a Mac, it leaves out the buttons in Safari while Option is not held, and
    # in the desktop app while Option is held. A fault leaves out the button that hides the panel.
    def _takes_tab(self, stop: Focusable, with_option: bool) -> bool:
        if stop is FocusPlace.PANEL_BUTTON and Fault.TAB_KEY_LEAVES_OUT_THE_HIDE_BUTTON in self._faults:
            return False

        return (self._system != OperatingSystem.MACOS or isinstance(stop, SimulatedTab)
            or stop is FocusPlace.PANEL_BORDER or with_option == (self._browser is Browser.SAFARI))

    # Moves the border to the right, with the end of the panel. Of the faults, one leaves both where they are, and one
    # takes the focus from the border.
    def _move_border(self) -> None:
        panel = self._selected.panel

        if panel is not None and Fault.RIGHT_KEY_LEAVES_THE_PANEL_ITS_SIZE not in self._faults:
            panel.widen(KEY_DISTANCES[Key.RIGHT])

        if Fault.MOVED_BORDER_LOSES_THE_KEYS in self._faults:
            self._give_focus(None)

    # Opens the menu of the tab with the focus on its first row, unless the matching fault is planted.
    def _open_tab_menu(self, tab: SimulatedTab) -> None:
        if Fault.MENU_KEYS_OPEN_NO_MENU not in self._faults:
            self._menu = SimulatedMenu(tab, Point(BOUNDS.left, BOUNDS.top + PAGES_TOP))
            self._open_menu_rows(MENU_ROWS, 0)

    # Opens a menu of the rows with the focus on the one at the place.
    def _open_menu_rows(self, rows: tuple[str, ...], place: int) -> None:
        self._rows = rows
        self._row = place
        self._give_focus(FocusPlace.MENU_ROW)

    # Goes down in the open menu, or picks the row with the focus and closes the menu.
    def _press_in_menu(self, key: Key | str) -> None:
        if key == Key.DOWN:
            self._row = (self._row + 1) % len(self._rows)
        elif key == Key.ENTER:
            row, menu = self._rows[self._row], self._menu
            self._menu = None

            if menu is None:
                self._pick_place(row)
            else:
                self._pick_row(row, menu.tab)
                self._keep_focus(menu.tab, Fault.DOCKED_TAB_LOSES_THE_KEYS)

    # Moves the panel to the edge of the row, unless the matching fault leaves it.
    def _pick_place(self, row: str) -> None:
        if Fault.PICKED_EDGE_LEAVES_THE_PANEL not in self._faults:
            self._selected.panel_move.put(row == RIGHT_EDGE)

        self._keep_focus(FocusPlace.MOVE_BUTTON, Fault.MOVED_PANEL_LOSES_THE_KEYS)

    # Gives the focus back to the control whose menu closed, unless the fault leaves it nowhere.
    def _keep_focus(self, control: Focusable, fault: Fault) -> None:
        self._give_focus(None if fault in self._faults else control)

    # The border beside the open panel at the left side, and the rows of the open menu that moves the panel.
    def _panel_controls(self) -> tuple[Control, ...]:
        hide = self._hide_button()

        if hide is None:
            return ()

        border = Control(Role.SEPARATOR, FOUND_PANEL, border_area(right(hide), hide.top),
            focused=self._focused is FocusPlace.PANEL_BORDER)
        is_open = self._focused is FocusPlace.MENU_ROW and self._rows == PLACE_ROWS
        rows = PLACE_ROWS if is_open else ()
        return (*(() if self._selected.panel_move.is_right else (border,)),
            *(Control(Role.OTHER, name, area)
                for name, area in zip(rows, list_rows(hide.left, bottom(hide), len(rows)))))


# The control and those it holds, with the focus on the focused one.
def _with_focus(control: Control, focused: Control) -> Control:
    return replace(control, focused=control.focused or control is focused,
        children=tuple(_with_focus(child, focused) for child in control.children))
