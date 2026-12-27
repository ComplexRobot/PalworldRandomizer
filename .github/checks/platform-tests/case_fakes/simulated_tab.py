from dataclasses import dataclass, field

from case_fakes.focus_place import FocusPlace
from case_fakes.simulated_categories import SimulatedCategories
from case_fakes.simulated_contents import SimulatedContents
from case_fakes.simulated_panel import SimulatedPanel
from case_fakes.simulated_panel_move import SimulatedPanelMove

# The width of the panel of the Settings page at its start.
SETTINGS_PANEL_WIDTH = 160


# A tab of the simulated app: the text of its page's search box, the caret's place in it, the contents that a case
# brought into the page, if any, the panel of the page that the user opened in it, or None while it shows another page,
# whether it shows the Settings page, how far that page is scrolled down, how wide its panel is with the border beside
# it, the place of the panel that the user opened, the opened categories of the Settings page, and which text box of its
# page had the focus last, the search box or that of the contents. With neither such a panel nor the Settings page it
# shows the New Tab page.
@dataclass(eq=False)
class SimulatedTab:
    text: str = ""
    caret: int = 0
    contents: SimulatedContents | None = None
    panel: SimulatedPanel | None = None
    shows_settings: bool = False
    settings_down: int = 0
    settings_panel_width: float = SETTINGS_PANEL_WIDTH
    panel_move: SimulatedPanelMove = field(default_factory=SimulatedPanelMove)
    categories: SimulatedCategories = field(default_factory=SimulatedCategories)
    last_text_box: FocusPlace = FocusPlace.SEARCH_BOX

    # Whether the tab shows the New Tab page.
    @property
    def shows_new_tab_page(self) -> bool:
        return self.panel is None and not self.shows_settings

    # Whether the contents show while the page does, which those in a hidden panel do not.
    @property
    def shows_contents(self) -> bool:
        is_panel_hidden = self.panel is not None and self.panel.is_hidden
        return self.contents is not None and not (self.contents.is_in_panel and is_panel_hidden)

    # Takes the contents into the page.
    def take_contents(self, contents: SimulatedContents) -> None:
        self.contents = contents

    # Opens the page with the panel.
    def open_panel_page(self) -> None:
        self.panel = SimulatedPanel()

    # Notes that the control in the page got the focus, when it is a text box.
    def note_focus(self, place: FocusPlace) -> None:
        if place in (FocusPlace.SEARCH_BOX, FocusPlace.CONTENTS):
            self.last_text_box = place

    # Loses the text of the search box.
    def lose_text(self) -> None:
        self.text = ""
        self.caret = 0

    # Gives the panel of the Settings page the width.
    def resize_settings_panel(self, width: float) -> None:
        self.settings_panel_width = width
