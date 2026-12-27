from dataclasses import dataclass, field

from case_fakes.simulated_contents import SimulatedContents
from case_fakes.simulated_panel import SimulatedPanel
from case_fakes.simulated_panel_move import SimulatedPanelMove


# A tab of the simulated app: the text of its page's search box, the caret's place in it, the contents that a case
# brought into the page, if any, and the panel of the page that the user opened in it, or None while it shows the New
# Tab page, with the place of this panel.
@dataclass(eq=False)
class SimulatedTab:
    text: str = ""
    caret: int = 0
    contents: SimulatedContents | None = None
    panel: SimulatedPanel | None = None
    panel_move: SimulatedPanelMove = field(default_factory=SimulatedPanelMove)
