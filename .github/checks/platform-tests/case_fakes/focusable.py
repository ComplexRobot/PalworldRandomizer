from case_fakes.focus_place import FocusPlace
from case_fakes.simulated_tab import SimulatedTab

# What can have the keyboard focus in the simulated app: a tab in the strip, or one of the other controls.
type Focusable = SimulatedTab | FocusPlace
