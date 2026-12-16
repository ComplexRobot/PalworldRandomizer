from case_fakes.simulated_app import SimulatedApp
from cases.other_window import OtherWindow
from driver.rectangle import Rectangle


# Another app's window over the simulated app: while it is open it takes the foreground and the input under it.
class SimulatedOtherWindow(OtherWindow):
    # Opens over the app.
    def __init__(self, app: SimulatedApp) -> None:
        self._app = app
        self._open = False

    # Opens over the area.
    def open_over(self, area: Rectangle) -> None:
        self._app.cover(area)
        self._open = True

    # Closes, when it is open.
    def close(self) -> None:
        if self._open:
            self._app.uncover()
            self._open = False
