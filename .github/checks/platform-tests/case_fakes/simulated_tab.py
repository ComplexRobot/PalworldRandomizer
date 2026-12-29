from dataclasses import dataclass, field

from case_fakes.focus_place import FocusPlace
from case_fakes.simulated_categories import SimulatedCategories
from case_fakes.simulated_contents import NOTCH_PIXELS, SimulatedContents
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

    # Types the text into the search box at the caret, which then stands behind it.
    def type_text(self, text: str) -> None:
        self.text = f"{self.text[:self.caret]}{text}{self.text[self.caret:]}"
        self.caret += len(text)

    # Moves the caret by the step, at most to an end of the text.
    def move_caret(self, step: int) -> None:
        self.caret = min(max(self.caret + step, 0), len(self.text))

    # Moves the caret by a word in the direction of the step.
    def move_caret_by_word(self, step: int) -> None:
        self.caret = _word_edge(self.text, self.caret, step)

    # Moves the caret before the text.
    def move_caret_to_start(self) -> None:
        self.caret = 0

    # Moves the caret behind the text.
    def move_caret_to_end(self) -> None:
        self.caret = len(self.text)

    # Loses the text of the search box.
    def lose_text(self) -> None:
        self.text = ""
        self.caret = 0

    # Scrolls the Settings page down by the notches of the wheel.
    def scroll_settings(self, notches: int) -> None:
        self.settings_down += notches * NOTCH_PIXELS

    # Scrolls the Settings page to its start.
    def scroll_settings_to_start(self) -> None:
        self.settings_down = 0

    # Gives the panel of the Settings page the width.
    def resize_settings_panel(self, width: float) -> None:
        self.settings_panel_width = width


# The caret's place after a move by a word from the caret in the step's direction: past the spaces, then to the edge
# of the word.
def _word_edge(text: str, caret: int, step: int) -> int:
    # Whether a character of the text stands at the place.
    def inside(place: int) -> bool:
        return 0 <= place < len(text)

    place = caret if step > 0 else caret - 1

    while inside(place) and text[place] == " ":
        place += step

    while inside(place) and text[place] != " ":
        place += step

    return place if step > 0 else place + 1
