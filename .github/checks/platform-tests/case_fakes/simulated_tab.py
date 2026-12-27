from dataclasses import dataclass

from case_fakes.simulated_panel_move import SimulatedPanelMove


# A tab of the simulated app: the text of its page's search box and the caret's place in it, and the place of
# the panel of the page that the user opened in it, or None while it shows the New Tab page.
@dataclass(eq=False)
class SimulatedTab:
    text: str = ""
    caret: int = 0
    panel_move: SimulatedPanelMove | None = None
