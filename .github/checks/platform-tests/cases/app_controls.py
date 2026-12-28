from abc import ABC, abstractmethod

from cases.control_state import ControlState


# Reads the controls of the app from its page itself, which also knows what no list of the controls of a system tells,
# such as whether a control is disabled. A read takes a fraction of the time that the list of all controls takes.
class AppControls(ABC):
    # The state of the control that has the name for a screen reader, as it is after the call.
    @abstractmethod
    def read(self, name: str) -> ControlState:
        pass
