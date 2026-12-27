from case_fakes.simulated_app import SimulatedApp
from cases.contents_state import ContentsState
from cases.page_contents import PageContents
from cases.panel_move_cases import PANEL_CONTENTS


# Brings contents into the page of the selected tab of the simulated app, or into its panel for the selector
# PANEL_CONTENTS.
class SimulatedPageContents(PageContents):
    # Acts on the app.
    def __init__(self, app: SimulatedApp) -> None:
        self._app = app

    # PageContents: puts the contents into the page at once.
    def put(self, selector: str, name: str, grows: bool = False) -> None:
        self._app.bring_contents(name, grows, selector == PANEL_CONTENTS)

    # PageContents: the state of the contents now.
    def read(self, name: str) -> ContentsState:
        return self._app.contents_state(name)
