from collections.abc import Callable, Mapping

from case_fakes.fault import Fault
from case_fakes.region import Region
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_keys import simulated_shortcuts
from case_fakes.simulated_layout import SimulatedLayout
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_undo_item import SimulatedUndoItem
from cases.geometry import contains
from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction
from cases.window_button import WindowButton
from driver.app_process import AppProcess
from driver.clock import Clock
from driver.control import Control
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.rectangle import Rectangle
from driver.show_state import ShowState
from driver.window_reader import WindowReader
from driver.window_state import WindowState

NORMAL_BOUNDS = Rectangle(100, 100, 800, 600)
SCREEN = Rectangle(0, 0, 1024, 768)
DRAG_THRESHOLD = 4
LATE_SECONDS = 0.5
MODIFIERS = frozenset({Key.CONTROL, Key.SHIFT, Key.ALT, Key.COMMAND})
TITLE = "Palworld Randomizer"

type Entry = SimulatedTab | SimulatedUndoItem


# The app as the decisions of #161 say it behaves, in one object that is all four services of a Target: real input
# lands where the pointer is, keys go to the focused search box unless a shortcut takes them, and every read reports
# the state at once. Each fault in faults changes one behavior. A late reaction waits on the clock.
class SimulatedApp(InputDevice, ControlReader, WindowReader, AppProcess):
    # Behaves as the app on the system, with the window buttons it draws when draws_window_buttons is set.
    def __init__(self, system: OperatingSystem, draws_window_buttons: bool, clock: Clock,
        faults: frozenset[Fault]) -> None:
        self._system = system
        self._clock = clock
        self._faults = faults
        self._draws_window_buttons = draws_window_buttons or Fault.BROWSER_DRAWS_WINDOW_BUTTONS in faults
        self._shortcuts = simulated_shortcuts(system, faults)
        self.running = False
        self.errors: list[str] = []
        self._start_callbacks: list[Callable[[], None]] = []
        self._reset()

    # Starts with one tab, a normal window in the foreground and no input held.
    def _reset(self) -> None:
        self._entries: list[Entry] = [SimulatedTab()]
        self._selected = self._entries[0]
        self._closed: list[SimulatedUndoItem] = []
        self._search_focused = False
        self._normal_bounds = NORMAL_BOUNDS
        self._show_state = ShowState.NORMAL
        self._foreground = True
        self._cover: Rectangle | None = None
        self._pointer = Point(0, 0)
        self._held_keys: set[Key | str] = set()
        self._keys_blocked = False
        self._dragged: SimulatedTab | None = None
        self._drag_start = Point(0, 0)
        self._dragging = False
        self._window_drag: RegionKind | None = None
        self._window_drag_start = Point(0, 0)
        self._cycled = False
        self.canceled_key = False
        self._late_tab_at: float | None = None
        self._restore_at: float | None = None

    # Calls the callback at each start of the app.
    def when_started(self, callback: Callable[[], None]) -> None:
        self._start_callbacks.append(callback)

    # AppProcess: starts the app afresh.
    def start(self) -> None:
        self._reset()
        self.errors = []
        self.running = True

        for callback in self._start_callbacks:
            callback()

    # AppProcess: whether the app runs.
    def is_running(self) -> bool:
        return self.running

    # AppProcess: the errors the app reported.
    def new_errors(self) -> tuple[str, ...]:
        return tuple(self.errors)

    # AppProcess: the app's output.
    def logs(self) -> Mapping[str, str]:
        return {"simulated app": f"{len(self._entries)} entries"}

    # AppProcess: stops the app.
    def stop(self) -> None:
        self.running = False

    # ControlReader: the window's controls now.
    def read_controls(self) -> Control:
        self._catch_up()
        return self._layout().root

    # WindowReader: the window's state now.
    def read_window(self) -> WindowState:
        self._catch_up()
        bounds = SCREEN if self._show_state == ShowState.MAXIMIZED else self._normal_bounds
        return WindowState(TITLE, bounds, self._show_state != ShowState.MINIMIZED, self._foreground,
            self._show_state)

    # Opens another window over the area, which takes the foreground.
    def cover(self, area: Rectangle) -> None:
        self._cover = area
        self._foreground = False

    # Gives the keyboard focus away, as the page does when its browser opens or shows another of its own tabs.
    def lose_focus(self) -> None:
        self._foreground = False

    # Closes the other window, which gives the foreground back.
    def uncover(self) -> None:
        self._cover = None
        self._foreground = True

    # InputDevice: moves the pointer, which moves a dragged tab.
    def move_pointer(self, point: Point) -> None:
        self._pointer = point

        if self._dragged is None:
            return

        moved = abs(point.left - self._drag_start.left) + abs(point.top - self._drag_start.top)
        self._dragging = self._dragging or moved > DRAG_THRESHOLD

        if self._dragging and Fault.DRAG_MOVES_NOTHING not in self._faults:
            self._move_dragged_tab(point)

    # InputDevice: clicks count times where the pointer is. A click that closed a tab is the last one of a double click.
    def click(self, button: MouseButton, count: int) -> None:
        if self._covered():
            return

        if count == 2 and button == MouseButton.LEFT and self._double_click(self._region()):
            return

        for _ in range(count):
            region = self._region()
            self._click_once(button, region)

            if (region is not None and region.kind == RegionKind.CLOSE_BUTTON
                and Fault.DOUBLE_CLICK_ON_AN_X_HITS_THE_NEXT_TAB not in self._faults):
                return

    # InputDevice: presses the button where the pointer is: on a tab it selects the tab and may start a drag, on
    # empty strip space or the bottom right corner it starts a move or a resize of the window.
    def press_button(self, button: MouseButton) -> None:
        region = self._region()

        if self._covered() or button != MouseButton.LEFT or region is None:
            return

        if region.kind == RegionKind.TAB and isinstance(region.item, SimulatedTab):
            self._click_tab(region.item)
            self._dragged = region.item
            self._drag_start = self._pointer
            self._dragging = False
        elif region.kind in (RegionKind.STRIP_SPACE, RegionKind.GRIP):
            self._window_drag = region.kind
            self._window_drag_start = self._pointer

    # InputDevice: releases the button, which ends a drag, a move or a resize.
    def release_button(self, button: MouseButton) -> None:
        if not (self._covered() and Fault.DRAG_SURVIVES_A_RELEASE_OVER_ANOTHER_WINDOW in self._faults):
            self._dragged = None
            self._dragging = False

        if self._window_drag is not None:
            self._end_window_drag(self._window_drag, self._window_drag_start)
            self._window_drag = None

    # InputDevice: presses the key, which runs a shortcut, moves the caret or types into the focused search box, and
    # notes in canceled_key whether the app canceled the key's default action: it does for each of its shortcuts but
    # back and forward, since no page has a history.
    def press_key(self, key: Key | str) -> None:
        self.canceled_key = False

        if not self._foreground:
            return

        self._held_keys.add(key)

        if key in MODIFIERS or self._keys_blocked:
            return

        modifiers = frozenset(held for held in self._held_keys if isinstance(held, Key) and held in MODIFIERS)
        shortcut = None if Fault.SHORTCUTS_DO_NOTHING in self._faults else self._shortcuts.get((modifiers, key))

        if shortcut is not None:
            self.canceled_key = (shortcut[0] not in (ShortcutAction.BACK, ShortcutAction.FORWARD)
                and Fault.SHORTCUTS_KEEP_THEIR_DEFAULT not in self._faults)
            self._run(*shortcut)

            if Fault.SHORTCUT_TYPES_ITS_CHARACTER in self._faults and isinstance(key, str):
                self._insert(key)
        elif key in (Key.LEFT, Key.RIGHT):
            self._move_caret(key, modifiers)
        elif isinstance(key, str) and (not modifiers & {Key.CONTROL, Key.COMMAND} or Key.ALT in modifiers):
            self._insert(key.upper() if Key.SHIFT in modifiers else key)

    # InputDevice: releases the key.
    def release_key(self, key: Key | str) -> None:
        self._held_keys.discard(key)

    # InputDevice: types the text into the focused search box.
    def type_text(self, text: str) -> None:
        if self._foreground and not self._keys_blocked:
            self._insert(text)

    # Applies the reactions whose time came: the late second tab and the end of a short maximize.
    def _catch_up(self) -> None:
        now = self._clock.now()

        if self._late_tab_at is not None and now >= self._late_tab_at:
            self._late_tab_at = None
            self._entries.append(SimulatedTab())

        if self._restore_at is not None and now >= self._restore_at:
            self._restore_at = None
            self._show_state = ShowState.NORMAL

    # The layout of the current state. The maximize button has the name Restore while the window is maximized, except on
    # macOS, where the driver names the button of the system.
    def _layout(self) -> SimulatedLayout:
        maximized = self._show_state == ShowState.MAXIMIZED
        bounds = SCREEN if maximized else self._normal_bounds
        return SimulatedLayout(bounds, self._entries, self._selected, self._search_focused, self._draws_window_buttons,
            Fault.WRAPPED_TABS_COVER_THE_WINDOW_BUTTONS in self._faults,
            maximized and self._system != OperatingSystem.MACOS)

    # The region under the pointer.
    def _region(self) -> Region | None:
        return self._layout().region_at(self._pointer)

    # Whether the other window lies under the pointer.
    def _covered(self) -> bool:
        return self._cover is not None and contains(self._cover, self._pointer)

    # Acts on a double-click and returns whether it took it whole: on empty strip space it maximizes or restores; on
    # a tab or the icon only the matching fault does.
    def _double_click(self, region: Region | None) -> bool:
        kind = None if region is None else region.kind
        faulty = {RegionKind.TAB: Fault.DOUBLE_CLICK_ON_A_TAB_MAXIMIZES,
            RegionKind.ICON: Fault.DOUBLE_CLICK_ON_THE_ICON_MAXIMIZES}

        if kind == RegionKind.STRIP_SPACE or faulty.get(kind) in self._faults:
            self._toggle_maximized()

            if Fault.DOUBLE_CLICK_MAXIMIZES_ONLY_FOR_A_MOMENT in self._faults:
                self._restore_at = self._clock.now() + LATE_SECONDS

        return kind == RegionKind.STRIP_SPACE

    # Acts on one click of the button on the region.
    def _click_once(self, button: MouseButton, region: Region | None) -> None:
        if region is None:
            return

        if button == MouseButton.MIDDLE:
            if region.kind == RegionKind.TAB and isinstance(region.item, SimulatedTab):
                self._close(region.item, Fault.MIDDLE_CLICK_LEAVES_NO_UNDO_ITEM in self._faults)

                if Fault.UNCAUGHT_ERROR_ON_A_MIDDLE_CLICK in self._faults:
                    self.errors.append("NullReferenceException in the strip")

            return

        self._keys_blocked = False
        self._left_click(region)

    # Acts on a left click on the region.
    def _left_click(self, region: Region) -> None:
        match region.kind, region.item:
            case RegionKind.WINDOW_BUTTON, WindowButton() as window_button:
                self._click_window_button(window_button)
            case RegionKind.CLOSE_BUTTON, SimulatedTab() as tab:
                if Fault.CLOSE_BUTTON_DOES_NOTHING not in self._faults:
                    self._close(tab, False)
            case RegionKind.TAB, SimulatedTab() as tab:
                self._click_tab(tab)
            case RegionKind.UNDO_ITEM, SimulatedUndoItem() as undo_item:
                self._restore(undo_item)
            case RegionKind.PLUS, _:
                self._add_tab(Fault.PLUS_LEAVES_THE_SELECTION not in self._faults)

                if Fault.PLUS_ADDS_A_LATE_SECOND_TAB in self._faults:
                    self._late_tab_at = self._clock.now() + LATE_SECONDS
            case RegionKind.SEARCH_BOX, _:
                self._search_focused = True
                self._selected.caret = len(self._selected.text)

    # Acts on a click on the window button, after which the keys stay away under the matching fault.
    def _click_window_button(self, button: WindowButton) -> None:
        if button == WindowButton.CLOSE and Fault.WINDOW_CLOSE_DOES_NOTHING not in self._faults:
            self.running = False

            if Fault.ERROR_ON_CLOSE in self._faults:
                self.errors.append("ObjectDisposedException on the way out")
        elif button == WindowButton.MINIMIZE and Fault.MINIMIZE_EXITS_THE_APP in self._faults:
            self.running = False
        elif button == WindowButton.MINIMIZE and Fault.MINIMIZE_DOES_NOTHING not in self._faults:
            self._show_state = ShowState.MINIMIZED
        elif button == WindowButton.MAXIMIZE and Fault.MAXIMIZE_DOES_NOTHING not in self._faults:
            self._toggle_maximized()

        self._keys_blocked = Fault.WINDOW_BUTTON_KEEPS_THE_KEYS in self._faults

    # Selects the clicked tab, unless the matching fault leaves the selection.
    def _click_tab(self, tab: SimulatedTab) -> None:
        if Fault.CLICK_SELECTS_NOTHING not in self._faults:
            self._select(tab)

    # Selects the tab, whose search box is then not focused.
    def _select(self, tab: SimulatedTab) -> None:
        self._selected = tab
        self._search_focused = False

    # Adds a tab after the last entry, selected when select is set.
    def _add_tab(self, select: bool) -> None:
        tab = SimulatedTab()
        self._entries.append(tab)

        if select:
            self._select(tab)

    # Closes the tab: an Undo item takes its place, or nothing when drop is set. When it was selected, the tab to its
    # right is selected, else the one to its left, else a new tab; the matching fault prefers the left.
    def _close(self, tab: SimulatedTab, drop: bool) -> None:
        index = self._entries.index(tab)
        tabs_before = [entry for entry in self._entries[:index] if isinstance(entry, SimulatedTab)]
        tabs_after = [entry for entry in self._entries[index + 1:] if isinstance(entry, SimulatedTab)]
        undo_item = SimulatedUndoItem(tab)
        self._entries[index:index + 1] = [] if drop else [undo_item]
        self._closed.append(undo_item)

        if tab is not self._selected:
            return

        order = [*reversed(tabs_before), *tabs_after] if Fault.CLOSE_SELECTS_THE_TAB_TO_THE_LEFT in self._faults \
            else [*tabs_after, *reversed(tabs_before)]

        if order:
            self._select(order[0])
        else:
            self._add_tab(True)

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
        tabs = [entry for entry in self._entries if isinstance(entry, SimulatedTab)]

        match action:
            case ShortcutAction.NEW_TAB if Fault.EXITS_ON_A_NEW_TAB_KEY in self._faults:
                self.running = False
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

    # Selects the tab one step on from the selected one, after the last the first and before the first the last. The
    # matching faults ignore every cycling key after the first, step the other way or stop at both ends.
    def _cycle(self, tabs: list[SimulatedTab], step: int) -> None:
        if self._cycled and Fault.SECOND_CYCLING_KEY_DOES_NOTHING in self._faults:
            return

        self._cycled = True
        direction = -1 if Fault.NEXT_AND_PREVIOUS_TAB_ARE_SWAPPED in self._faults else 1
        place = tabs.index(self._selected) + direction * step

        if 0 <= place < len(tabs) or Fault.NEXT_TAB_STOPS_AT_THE_LAST not in self._faults:
            self._select(tabs[place % len(tabs)])

    # Moves the caret of the focused search box: by a word with Option on the Mac, by a character with no modifier.
    def _move_caret(self, key: Key, modifiers: frozenset[Key]) -> None:
        tab = self._selected

        if not self._search_focused:
            return

        step = -1 if key == Key.LEFT else 1

        if modifiers == {Key.ALT} and self._system == OperatingSystem.MACOS:
            tab.caret = tab.caret + step if Fault.WORD_MOVES_BY_ONE_CHARACTER in self._faults \
                else _word_edge(tab.text, tab.caret, step)
        elif not modifiers:
            tab.caret = min(max(tab.caret + step, 0), len(tab.text))

    # Types the text into the focused search box, at the caret or, under the matching fault, at the end.
    def _insert(self, text: str) -> None:
        if not self._search_focused:
            return

        tab = self._selected
        at = len(tab.text) if Fault.TYPING_IGNORES_THE_CARET in self._faults else tab.caret
        tab.text = tab.text[:at] + text + tab.text[at:]
        tab.caret = at + len(text)

    # Moves the dragged tab before or after the entry under the point, by the half of it the point is in, or to the
    # last place when that entry is the plus.
    def _move_dragged_tab(self, point: Point) -> None:
        region = self._layout().entry_region(point)

        if region is None or region.item is self._dragged or self._dragged is None:
            return

        self._entries.remove(self._dragged)

        if region.kind == RegionKind.PLUS or not isinstance(region.item, SimulatedTab | SimulatedUndoItem):
            self._entries.append(self._dragged)
            return

        index = self._entries.index(region.item)
        after = point.left >= region.area.center.left
        self._entries.insert(index + 1 if after else index, self._dragged)

    # Moves or resizes the normal window by the pointer's offset from the start, unless the matching fault.
    def _end_window_drag(self, kind: RegionKind, start: Point) -> None:
        across = self._pointer.left - start.left
        down = self._pointer.top - start.top
        bounds = self._normal_bounds

        if kind == RegionKind.STRIP_SPACE and Fault.MOVE_DOES_NOTHING not in self._faults:
            self._normal_bounds = Rectangle(bounds.left + across, bounds.top + down, bounds.width, bounds.height)
        elif kind == RegionKind.GRIP and Fault.RESIZE_DOES_NOTHING not in self._faults:
            self._normal_bounds = Rectangle(bounds.left, bounds.top, bounds.width + across, bounds.height + down)

    # Switches the window between maximized and normal.
    def _toggle_maximized(self) -> None:
        self._show_state = ShowState.NORMAL if self._show_state == ShowState.MAXIMIZED else ShowState.MAXIMIZED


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
