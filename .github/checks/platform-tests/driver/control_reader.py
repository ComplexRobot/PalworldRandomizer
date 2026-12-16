from abc import ABC, abstractmethod

from driver.control import Control


# Reads the app's live controls from the system's accessibility interface, never from pictures, a mirror or test ids.
class ControlReader(ABC):
    # Returns the control that holds all of the app window's content, as the system reports it now.
    @abstractmethod
    def read_controls(self) -> Control:
        pass
