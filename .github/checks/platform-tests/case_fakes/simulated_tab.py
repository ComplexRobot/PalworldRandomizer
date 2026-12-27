from dataclasses import dataclass

from case_fakes.simulated_contents import SimulatedContents
from case_fakes.simulated_panel import SimulatedPanel


# A tab of the simulated app: the text of its page's search box, the caret's place in it, the contents that a case
# brought into the page, if any, the panel of the page that the user opened in it, or None while it shows another page,
# and whether it shows the Settings page. With neither such a panel nor the Settings page it shows the New Tab page.
@dataclass(eq=False)
class SimulatedTab:
    text: str = ""
    caret: int = 0
    contents: SimulatedContents | None = None
    panel: SimulatedPanel | None = None
    shows_settings: bool = False

    # Whether the tab shows the New Tab page.
    @property
    def shows_new_tab_page(self) -> bool:
        return self.panel is None and not self.shows_settings
