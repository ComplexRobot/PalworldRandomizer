from case_fakes.simulated_app import SimulatedApp
from cases.contents_state import ContentsState
from cases.page_contents import PageContents


# Brings contents into the page of the selected tab of the simulated app, whatever the selector.
class SimulatedPageContents(PageContents):
    # Acts on the app.
    def __init__(self, app: SimulatedApp) -> None:
        self._app = app

    # PageContents: puts the contents into the page at once.
    def put(self, selector: str, name: str, grows: bool = False) -> ContentsState:
        self._app.bring_contents(name, grows)
        return self.read(name)

    # PageContents: the state of the contents now.
    def read(self, name: str) -> ContentsState:
        return self._app.contents_state(name)
