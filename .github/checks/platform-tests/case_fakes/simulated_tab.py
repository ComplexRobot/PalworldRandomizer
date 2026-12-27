from dataclasses import dataclass

from case_fakes.simulated_panel import SimulatedPanel


# A tab of the simulated app: the text of its page's search box, the caret's place in it, and the panel of the page that
# the user opened in it, or None while it shows the New Tab page.
@dataclass(eq=False)
class SimulatedTab:
    text: str = ""
    caret: int = 0
    panel: SimulatedPanel | None = None
