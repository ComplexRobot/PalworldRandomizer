from case_fakes.randomizer_app import RandomizerApp
from cases.app_controls import AppControls
from cases.control_state import ControlState


# Reads the controls of the simulated app.
class SimulatedAppControls(AppControls):
    # Acts on the app.
    def __init__(self, app: RandomizerApp) -> None:
        self._app = app

    # AppControls: the state of the control now.
    def read(self, name: str) -> ControlState:
        return self._app.control_state(name)
