from dataclasses import dataclass, field

from case_fakes.simulated_contents import SimulatedContents
from case_fakes.simulated_panel import SimulatedPanel
from case_fakes.simulated_panel_move import SimulatedPanelMove


# A tab of the simulated app: the text of its page's search box, the caret's place in it, the contents that a case
# brought into the page, if any, the panel of the page that the user opened in it, or None while it shows another page,
# whether it shows the Settings page, and the place of this panel. With neither such a panel nor the Settings page it
# shows the New Tab page.
@dataclass(eq=False)
class SimulatedTab:
    text: str = ""
    caret: int = 0
    contents: SimulatedContents | None = None
    panel: SimulatedPanel | None = None
    shows_settings: bool = False
    panel_move: SimulatedPanelMove = field(default_factory=SimulatedPanelMove)

    # Whether the tab shows the New Tab page.
    @property
    def shows_new_tab_page(self) -> bool:
        return self.panel is None and not self.shows_settings
