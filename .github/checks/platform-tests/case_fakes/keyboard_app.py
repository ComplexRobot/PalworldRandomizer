from collections.abc import Sequence
from dataclasses import replace

from case_fakes.border_moving_app import BORDER_WIDTH
from case_fakes.docking_app import DockingApp
from case_fakes.fault import Fault
from case_fakes.simulated_app import BOUNDS, MODIFIERS
from case_fakes.simulated_layout import MENU_ROWS, PAGES_TOP, ROW_HEIGHT
from case_fakes.simulated_menu import SimulatedMenu
from case_fakes.simulated_tab import SimulatedTab
from cases.browser import Browser
from cases.docking_keys_cases import LEFT_EDGE, MAC_MENU_KEYS, MENU_KEYS, RIGHT_EDGE
from cases.geometry import bottom, right
from cases.new_tab_page import FOUND_PANEL
from cases.operating_system import OperatingSystem
from cases.panel_cases import HIDE_PANEL
from cases.panel_move_cases import MOVE_BUTTON
from cases.target_profile import TargetProfile
from driver.clock import Clock
from driver.control import Control
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role

# A place in the order of the keys: a tab, or a control of the app by its name. HIDE_PANEL also stands for the strip of
# the hidden panel, and FOUND_PANEL for the border beside the open one.
type Stop = SimulatedTab | str

# The plus, the only button of the strip in the order of the simulated app.
PLUS = "New tab"

# The rows of the menu that moves the panel, and the width of one.
PLACE_ROWS = (LEFT_EDGE, RIGHT_EDGE)
PLACE_ROW_WIDTH = 100

# How far a press of Right moves the border.
KEY_DISTANCE = 16


# The simulated app with the keys that go from control to control: Tab through the strip and the page, the arrow keys
# from tab to tab, in a menu and in the border beside the panel, and the keys that open and pick. The panel notes
# by itself whether its button or its strip has the keys.
class KeyboardApp(DockingApp):
    # Starts the app of the profile, whose browser decides which controls the Tab key goes to.
    def __init__(self, profile: TargetProfile, clock: Clock, faults: frozenset[Fault]) -> None:
        super().__init__(profile, clock, faults)
        self._browser = profile.browser

    # Starts with no key pressed that goes from control to control, and no menu that a key opened.
    def _reset(self) -> None:
        super()._reset()
        self._stop: Stop | None = None
        self._rows: tuple[str, ...] = ()
        self._row = 0

    # ControlReader: the controls of the app with the border beside the panel, the open menu that moves the panel, and
    # the keys on the control or the row that has them.
    def read_controls(self) -> Control:
        root = super().read_controls()
        root = replace(root, children=(*root.children, *self._panel_controls()))
        controls = list(root.walk())
        stop = self._stop

        if self._rows:
            focused = _named(controls, Role.OTHER, self._rows[self._row])
        elif isinstance(stop, SimulatedTab):
            tabs = [control for control in controls if control.role is Role.TAB]
            focused = tabs[self._open_tabs().index(stop)]
        elif stop is not None:
            focused = _named(controls, Role.SEPARATOR if stop == FOUND_PANEL else Role.BUTTON, stop)
        else:
            return root

        return _with_keys(root, focused)

    # InputDevice: clicks, which takes the keys from the control that a key brought them to.
    def click(self, button: MouseButton, count: int) -> None:
        self._stop = None
        self._rows = ()
        super().click(button, count)

    # InputDevice: presses the key. The app keeps each key that goes from control to control or acts on one from the
    # rest of it.
    def press_key(self, key: Key | str) -> None:
        held = frozenset(held for held in self._held_keys if isinstance(held, Key) and held in MODIFIERS)

        if not self.has_focus or not self._acts_on(key, held):
            super().press_key(key)

    # Acts on the key with the held modifiers, and returns whether it did. SimulatedApp itself moves the keys on Tab in
    # the open language list and on the Settings page.
    def _acts_on(self, key: Key | str, held: frozenset[Key]) -> bool:
        stop = self._stop

        if self._rows:
            self._press_in_menu(key)
        elif (key == Key.TAB and Key.CONTROL not in held and self._languages.focused_row is None
            and not self._selected.shows_settings):
            self._go_on(Key.SHIFT in held, Key.ALT in held)
        elif isinstance(stop, SimulatedTab) and (*held, key) == self._menu_keys:
            self._open_tab_menu(stop)
        elif isinstance(stop, SimulatedTab) and key == Key.LEFT:
            tabs = self._open_tabs()
            self._stop = tabs[tabs.index(stop) - 1]
        elif stop == FOUND_PANEL and key == Key.RIGHT:
            self._move_border()
        elif stop == MOVE_BUTTON and key == Key.ENTER:
            self._rows = PLACE_ROWS
            self._row = int(self._selected.panel_move.is_right)
        else:
            return False

        return True

    # The keys that open the menu of a tab, a modifier and a key.
    @property
    def _menu_keys(self) -> tuple[Key | str, ...]:
        return MAC_MENU_KEYS if self._system == OperatingSystem.MACOS else MENU_KEYS

    # Goes to the next stop in the order of the keys, or to the one before when back is set, and stays at the last one.
    # From a page without a control that has the keys, the way starts between the strip and the page.
    def _go_on(self, back: bool, with_option: bool) -> None:
        strip, page = (self._selected, PLUS), self._page_stops()
        stops = (*strip, *page)
        panel = self._selected.panel
        current = HIDE_PANEL if panel is not None and panel.has_keys else self._stop
        place = len(strip) if current is None else stops.index(current)
        ahead: Sequence[Stop] = stops[:place][::-1] if back else stops[place + (current is not None):]
        reached = [stop for stop in ahead if self._takes_tab(stop, with_option)]

        if reached:
            self._go_to(reached[0])

    # The stops in the page of the selected tab. The border beside the panel is the end of the page while the panel
    # stands at the left side, and the simulated app has none at the other side.
    def _page_stops(self) -> tuple[Stop, ...]:
        tab = self._selected

        if tab.panel is None:
            return ()

        if tab.panel.is_hidden:
            return (HIDE_PANEL,)

        return (MOVE_BUTTON, HIDE_PANEL, *(() if tab.panel_move.is_right else (FOUND_PANEL,)))

    # Whether the Tab key goes to the stop. On a Mac, it leaves out the buttons in Safari while Option is not held, and
    # in the desktop app while Option is held. A fault leaves out the button that hides the panel.
    def _takes_tab(self, stop: Stop, with_option: bool) -> bool:
        if stop == HIDE_PANEL and Fault.TAB_KEY_LEAVES_OUT_THE_HIDE_BUTTON in self._faults:
            return False

        return (self._system != OperatingSystem.MACOS or isinstance(stop, SimulatedTab) or stop == FOUND_PANEL
            or with_option == (self._browser is Browser.SAFARI))

    # Gives the keys to the stop.
    def _go_to(self, stop: Stop) -> None:
        panel = self._selected.panel
        self._search_focused = False
        self._stop = None if stop == HIDE_PANEL else stop

        if panel is not None:
            panel.has_keys = stop == HIDE_PANEL

    # Moves the border to the right, with the end of the panel. Of the faults, one leaves both where they are, and one
    # takes the keys from the border.
    def _move_border(self) -> None:
        panel = self._selected.panel

        if panel is not None and Fault.RIGHT_KEY_LEAVES_THE_PANEL_ITS_SIZE not in self._faults:
            panel.width += KEY_DISTANCE

        if Fault.MOVED_BORDER_LOSES_THE_KEYS in self._faults:
            self._stop = None

    # Opens the menu of the tab with the keys on its first row, unless the matching fault is planted.
    def _open_tab_menu(self, tab: SimulatedTab) -> None:
        if Fault.MENU_KEYS_OPEN_NO_MENU not in self._faults:
            self._menu = SimulatedMenu(tab, Point(BOUNDS.left, BOUNDS.top + PAGES_TOP))
            self._rows = MENU_ROWS
            self._row = 0

    # Goes down in the open menu, or picks the row with the keys and closes the menu.
    def _press_in_menu(self, key: Key | str) -> None:
        if key == Key.DOWN:
            self._row = (self._row + 1) % len(self._rows)
        elif key == Key.ENTER:
            row, menu = self._rows[self._row], self._menu
            self._rows = ()
            self._menu = None

            if menu is None:
                self._pick_place(row)
            else:
                self._pick_row(row, menu.tab)
                self._keep_keys(menu.tab, Fault.DOCKED_TAB_LOSES_THE_KEYS)

    # Moves the panel to the edge of the row, unless the matching fault leaves it.
    def _pick_place(self, row: str) -> None:
        if Fault.PICKED_EDGE_LEAVES_THE_PANEL not in self._faults:
            self._selected.panel_move.is_right = row == RIGHT_EDGE

        self._keep_keys(MOVE_BUTTON, Fault.MOVED_PANEL_LOSES_THE_KEYS)

    # Gives the keys back to the stop whose menu closed, unless the fault leaves them nowhere.
    def _keep_keys(self, stop: Stop, fault: Fault) -> None:
        self._go_to(stop)

        if fault in self._faults:
            self._stop = None

    # The border beside the open panel at the left side, and the rows of the open menu that moves the panel.
    def _panel_controls(self) -> tuple[Control, ...]:
        hide = self._hide_button()

        if hide is None:
            return ()

        border = Rectangle(right(hide), hide.top, BORDER_WIDTH, bottom(BOUNDS) - hide.top)
        rows = self._rows if self._rows == PLACE_ROWS else ()
        return (*(() if self._selected.panel_move.is_right else (Control(Role.SEPARATOR, FOUND_PANEL, border),)),
            *(Control(Role.OTHER, name, Rectangle(hide.left, bottom(hide) + place * ROW_HEIGHT, PLACE_ROW_WIDTH,
                ROW_HEIGHT)) for place, name in enumerate(rows)))


# The first of the controls with the role and the name.
def _named(controls: Sequence[Control], role: Role, name: str) -> Control:
    return next(control for control in controls if control.role is role and control.name == name)


# The control and those it holds, with the keys on the focused one.
def _with_keys(control: Control, focused: Control) -> Control:
    return replace(control, focused=control.focused or control is focused,
        children=tuple(_with_keys(child, focused) for child in control.children))
