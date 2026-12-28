from case_fakes.randomizer_app import RandomizerApp
from cases.page_storage import PageStorage


# Changes the storage of the simulated app.
class SimulatedPageStorage(PageStorage):
    # Acts on the app.
    def __init__(self, app: RandomizerApp) -> None:
        self._app = app

    # PageStorage: damages the entry at once, whatever the text, because every text of a case holds no settings.
    def save_text(self, name: str, text: str) -> None:
        self._app.damage_entry(name)
