from dataclasses import dataclass

from case_fakes.simulated_panel import SimulatedPanel


# A tab of the simulated app: the text of its page's search box and the caret's place in it, and the panel of the page
# that the user opened in the place of the New Tab page, or None.
@dataclass(eq=False)
class SimulatedTab:
    text: str = ""
    caret: int = 0
    panel: SimulatedPanel | None = None
