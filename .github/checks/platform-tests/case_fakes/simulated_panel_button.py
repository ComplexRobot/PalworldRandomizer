from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.simulated_focus import SimulatedFocus
from case_fakes.simulated_panel import SimulatedPanel


# The button that hides the panel of the page in use of the simulated app, or the strip of the hidden panel in the place
# of this button, which opens the panel again.
class SimulatedPanelButton:
    # Gives the focus to what stands in the place of a pressed button.
    def __init__(self, focus: SimulatedFocus, faults: frozenset[Fault]) -> None:
        self._focus = focus
        self._faults = faults

    # Takes a click.
    def click(self) -> None:
        self._press(Fault.CLICK_LEAVES_THE_PANEL_HIDDEN)

    # Takes the Space key, which presses the button or the strip when it has the focus.
    def press_space(self) -> None:
        if self._focus.focused is FocusPlace.PANEL_BUTTON:
            self._press(Fault.SPACE_LEAVES_THE_PANEL_HIDDEN)

    # Hides the panel or opens it again, unless the fault or another one keeps it as it is, and gives the focus to what
    # then stands in its place.
    def _press(self, fault: Fault) -> None:
        panel = self._focus.selected.panel

        if panel is None:
            return

        if panel.toggle(self._faults, fault):
            self._focus.give(self._control_in_place(panel))

        self._fit_contents(panel)

    # What gets the focus once the panel hid or opened: the contents in an open panel if they were the last text box
    # with the focus, else the button of the panel or its strip. The matching fault gives the strip none.
    def _control_in_place(self, panel: SimulatedPanel) -> FocusPlace | None:
        if panel.is_hidden and Fault.HIDDEN_PANEL_LEAVES_THE_KEYS_OUTSIDE in self._faults:
            return None

        tab = self._focus.selected
        holds_contents = tab.contents is not None and tab.contents.is_in_panel and not panel.is_hidden
        return FocusPlace.CONTENTS if holds_contents and tab.last_text_box is FocusPlace.CONTENTS \
            else FocusPlace.PANEL_BUTTON

    # Makes the contents of the main part larger beside a hidden panel, and gives them their former size beside an open
    # one. Of the faults, one leaves them above their place, and one takes their scroll position.
    def _fit_contents(self, panel: SimulatedPanel) -> None:
        contents = self._focus.selected.contents

        if contents is None:
            return

        if panel.is_hidden:
            contents.grow()
        else:
            contents.shrink(self._faults, Fault.OPENED_PANEL_LEAVES_A_GROWN_BOX_ABOVE_ITS_PLACE)
            contents.lose(self._faults, Fault.REOPENED_PANEL_LOSES_THE_SCROLL_POSITION)
