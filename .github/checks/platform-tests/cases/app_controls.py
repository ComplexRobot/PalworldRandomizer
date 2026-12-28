from abc import ABC, abstractmethod

from cases.control_state import ControlState


# Reads the controls of the app from its page itself, which also knows what no list of the controls of a system tells,
# such as whether a control is disabled, and changes the storage of the page. A read takes a fraction of the time that
# the list of all controls takes.
class AppControls(ABC):
    # The state of the control that has the name for a screen reader, as it is after the call.
    @abstractmethod
    def read(self, name: str) -> ControlState:
        pass

    # Puts the text into the entry of the name in the local storage of the page.
    @abstractmethod
    def save_text(self, name: str, text: str) -> None:
        pass
