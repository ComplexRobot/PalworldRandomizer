from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.focusable import Focusable
from case_fakes.simulated_contents import SimulatedContents
from case_fakes.simulated_docks import SimulatedDocks
from case_fakes.simulated_tab import SimulatedTab

# The controls that keep the focus when a click lands on something that takes none.
KEPT_FOCUS = frozenset({FocusPlace.SEARCH_BOX, FocusPlace.CONTENTS, FocusPlace.PANEL_BUTTON})


# What the keys of the simulated app go to: the selected tab, whose page is in use, and the control with the focus, or
# None.
class SimulatedFocus:
    # Starts in the search box of the first tab, unless the matching fault leaves the focus outside. The docks learn
    # which tab is in use.
    def __init__(self, first: SimulatedTab, docks: SimulatedDocks, faults: frozenset[Fault]) -> None:
        self._docks = docks
        self._faults = faults
        self.selected = first
        self.focused: Focusable | None = None

        if Fault.START_LEAVES_THE_KEYS_OUTSIDE not in faults:
            self.give(FocusPlace.SEARCH_BOX)

    # The contents of the page of the selected tab while their text box has the focus, else None.
    @property
    def focused_contents(self) -> SimulatedContents | None:
        return self.selected.contents if self.focused is FocusPlace.CONTENTS else None

    # Gives the focus to the control, or to none, and takes it from the one that had it. Its page remembers a text box.
    def give(self, focused: Focusable | None) -> None:
        self.focused = focused

        if isinstance(focused, FocusPlace):
            self.selected.note_focus(focused)

    # Gives the search box the focus, with the caret after its text.
    def give_to_search_box(self) -> None:
        self.give(FocusPlace.SEARCH_BOX)
        self.selected.move_caret_to_end()

    # Takes a click anywhere, which takes the focus from each control that is none of KEPT_FOCUS.
    def take_click(self) -> None:
        if self.focused not in KEPT_FOCUS:
            self.give(None)

    # Selects the tab and gives the focus to its page. The matching faults take from the contents of a tab that was not
    # selected.
    def select(self, tab: SimulatedTab) -> None:
        self._docks.use(tab)

        if tab is not self.selected and tab.contents is not None:
            tab.contents.lose(self._faults, Fault.SHOWN_PAGE_LOSES_THE_TYPED_TEXT,
                Fault.SHOWN_PAGE_LOSES_THE_SELECTED_TEXT, Fault.SHOWN_PAGE_LOSES_THE_SCROLL_POSITION)

        self.selected = tab
        self.give(self._control_in_page(tab))

    # What gets the focus in the page of the tab: the contents if they were the last text box with the focus and show,
    # else the search box of a New Tab page with the caret where the user left it. Of the faults, one leaves out the
    # contents, and one the search box.
    def _control_in_page(self, tab: SimulatedTab) -> FocusPlace | None:
        if (tab.last_text_box is FocusPlace.CONTENTS and tab.shows_contents
            and Fault.SHOWN_PAGE_LOSES_THE_FOCUS not in self._faults):
            return FocusPlace.CONTENTS

        gives_search_box = tab.shows_new_tab_page and Fault.SHOWN_TAB_LEAVES_THE_KEYS_OUTSIDE not in self._faults
        return FocusPlace.SEARCH_BOX if gives_search_box else None
