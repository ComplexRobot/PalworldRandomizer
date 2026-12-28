from case_fakes.entry import Entry, open_tabs
from case_fakes.fault import Fault
from case_fakes.simulated_docks import SimulatedDocks
from case_fakes.simulated_focus import SimulatedFocus
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_undo_item import SimulatedUndoItem
from driver.clock import Clock

# How far down the matching fault opens the Settings page, which leaves the order of dates behind the strip.
SETTINGS_DOWN = 600

# The seconds after which the late second tab of the matching fault comes.
LATE_SECONDS = 0.5


# The entries of the strip of the simulated app, which are its open tabs and the Undo items of closed ones. The class
# adds, closes, brings back and moves a tab, and goes from tab to tab.
class SimulatedTabs:
    # Starts with the selected tab alone. A late tab waits on the clock.
    def __init__(self, focus: SimulatedFocus, docks: SimulatedDocks, clock: Clock, faults: frozenset[Fault]) -> None:
        self._focus = focus
        self._docks = docks
        self._clock = clock
        self._faults = faults
        self._closed: list[SimulatedUndoItem] = []
        self._late_tab_at: float | None = None
        self.entries: list[Entry] = [focus.selected]

    # The open tabs, in the order of the strip.
    @property
    def opened(self) -> list[SimulatedTab]:
        return open_tabs(self.entries)

    # The open tab whose page the middle shows, or None while every open tab is docked.
    @property
    def middle(self) -> SimulatedTab | None:
        return self._docks.middle(self.opened)

    # Adds a tab after the last entry, selected when select is set, with the Settings page when shows_settings is.
    def add(self, select: bool, shows_settings: bool = False) -> None:
        is_down = shows_settings and Fault.SETTINGS_PAGE_OPENS_SCROLLED_DOWN in self._faults
        tab = SimulatedTab(shows_settings=shows_settings, settings_down=SETTINGS_DOWN if is_down else 0)
        self.entries.append(tab)
        self._docks.add(tab)

        if select:
            self._focus.select(tab)

    # Adds a selected tab, as the plus does. Of the faults, one leaves the selection, and one lets a second tab follow.
    def click_plus(self) -> None:
        self.add(Fault.PLUS_LEAVES_THE_SELECTION not in self._faults)

        if Fault.PLUS_ADDS_A_LATE_SECOND_TAB in self._faults:
            self._late_tab_at = self._clock.now() + LATE_SECONDS

    # Adds the late second tab once its time came.
    def catch_up(self) -> None:
        if self._late_tab_at is not None and self._clock.now() >= self._late_tab_at:
            self._late_tab_at = None
            self.add(False)

    # Closes the tab: an Undo item takes its place, or nothing when drop is set. When it was selected, another one is.
    def close(self, tab: SimulatedTab, drop: bool = False) -> None:
        index = self.entries.index(tab)
        next_tab = self._tab_after_closing(tab)
        undo_item = SimulatedUndoItem(tab)
        self.entries[index:index + 1] = [] if drop else [undo_item]
        self._closed.append(undo_item)

        if tab is not self._focus.selected:
            self._go_on_without(index + 1)
        elif next_tab is None:
            self.add(True)
        else:
            self._focus.select(next_tab)

    # Brings back the Undo item's tab in its place and selects it.
    def restore(self, undo_item: SimulatedUndoItem) -> None:
        tab = SimulatedTab() if Fault.UNDO_BRINGS_BACK_A_NEW_TAB in self._faults else undo_item.tab
        index = self.entries.index(undo_item)

        if Fault.UNDO_PUTS_THE_TAB_LAST in self._faults:
            del self.entries[index]
            self.entries.append(tab)
        else:
            self.entries[index] = tab

        self._focus.select(tab)

    # Brings back the tab closed last whose Undo item is still in the strip, if any.
    def restore_last(self) -> None:
        waiting = [undo_item for undo_item in self._closed if undo_item in self.entries]

        if waiting:
            self.restore(waiting[-1])

    # Moves the tab one place to the right.
    def move_right(self, tab: SimulatedTab) -> None:
        place = self.entries.index(tab)
        self.entries.remove(tab)
        self.entries.insert(place + 1, tab)

    # Selects the open tab of the number, counted from 1, and none when too few are open. The matching fault takes the
    # last tab for the ninth.
    def select_number(self, number: int) -> None:
        tabs = self.opened

        if number == 9 and Fault.NINTH_DIGIT_SELECTS_THE_LAST_TAB in self._faults:
            self._focus.select(tabs[-1])
        elif number <= len(tabs):
            self._focus.select(tabs[number - 1])

    # Selects the tab one step on from the selected one, after the last the first and before the first the last. The
    # matching faults step the other way or stop at both ends.
    def cycle(self, step: int) -> None:
        tabs = self.opened
        direction = -1 if Fault.NEXT_AND_PREVIOUS_TAB_ARE_SWAPPED in self._faults else 1
        place = tabs.index(self._focus.selected) + direction * step

        if 0 <= place < len(tabs) or Fault.NEXT_TAB_STOPS_AT_THE_LAST not in self._faults:
            self._focus.select(tabs[place % len(tabs)])

    # Adds a tab at the place among the entries when every open tab is docked, so that the middle shows a page.
    def fill_middle(self, place: int) -> None:
        if self.middle is None:
            tab = SimulatedTab()
            self.entries.insert(place, tab)
            self._docks.add(tab)

    # Fills the middle after a tab that was not selected closed before the place among the entries. The page in use
    # keeps the focus where it is, unless the matching fault moves it to its search box.
    def _go_on_without(self, place: int) -> None:
        self.fill_middle(place)

        if Fault.CLOSED_TAB_MOVES_THE_FOCUS in self._faults:
            self._focus.give_to_search_box()

    # The tab that is selected once the selected tab closes. After a docked tab, that is the one in the middle. After
    # another one, it is the first tab to its right that is not docked, else such a tab to its left, else none. The
    # matching fault prefers the left.
    def _tab_after_closing(self, tab: SimulatedTab) -> SimulatedTab | None:
        if self._docks.edge_of(tab) is not None:
            return self.middle

        tabs = self.opened
        place = tabs.index(tab)
        before, after = ([other for other in side if self._docks.edge_of(other) is None]
            for side in (reversed(tabs[:place]), tabs[place + 1:]))
        order = [*before, *after] if Fault.CLOSE_SELECTS_THE_TAB_TO_THE_LEFT in self._faults else [*after, *before]
        return order[0] if order else None
