from case_fakes.fault import Fault
from case_fakes.simulated_dates import SimulatedDates
from case_fakes.simulated_docking import SimulatedDocking
from case_fakes.simulated_docks import SimulatedDocks
from case_fakes.simulated_focus import SimulatedFocus
from case_fakes.simulated_languages import SimulatedLanguages
from case_fakes.simulated_layout import SimulatedLayout
from case_fakes.simulated_panel_button import SimulatedPanelButton
from case_fakes.simulated_process import SimulatedProcess
from case_fakes.simulated_tab import SimulatedTab
from case_fakes.simulated_tab_menu import SimulatedTabMenu
from case_fakes.simulated_tabs import SimulatedTabs
from case_fakes.simulated_typing import SimulatedTyping
from case_fakes.simulated_window import BOUNDS, SimulatedWindow
from cases.target_profile import TargetProfile
from driver.clock import Clock


# The parts that hold the state of the simulated app from a start or a reload to the next one, for the classes that act
# on the input, and the layout of this state.
class SimulatedParts:
    # Builds the parts of an app with one tab on the target of the profile. The process outlasts them, and the languages
    # and the dates hold what the app kept from before. It draws window buttons in the desktop app, and under the
    # matching fault in a browser too.
    def __init__(self, profile: TargetProfile, process: SimulatedProcess, clock: Clock, languages: SimulatedLanguages,
        dates: SimulatedDates, faults: frozenset[Fault]) -> None:
        first = SimulatedTab()
        self._faults = faults
        self._draws_window_buttons = profile.is_desktop or Fault.BROWSER_DRAWS_WINDOW_BUTTONS in faults
        self.process = process
        self.languages = languages
        self.dates = dates
        self.window = SimulatedWindow(faults)
        self.docks = SimulatedDocks(first)
        self.focus = SimulatedFocus(first, self.docks, faults)
        self.tabs = SimulatedTabs(self.focus, self.docks, clock, faults)
        self.docking = SimulatedDocking(self.focus, self.tabs, self.docks, faults)
        self.menu = SimulatedTabMenu(self.tabs, self.docking, faults)
        self.typing = SimulatedTyping(self.focus, profile.operating_system, faults)
        self.panel_button = SimulatedPanelButton(self.focus, faults)

    # The layout of the current state.
    def layout(self) -> SimulatedLayout:
        return SimulatedLayout(BOUNDS, self.tabs.entries, self.focus.selected, self.focus.focused,
            self._draws_window_buttons, self.languages, self.dates, self.menu.opened, self._faults, self.docks)
