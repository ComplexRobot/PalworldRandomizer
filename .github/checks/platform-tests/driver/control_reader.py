from abc import ABC, abstractmethod

from driver.control import Control


# Reads the app's live controls from the system's accessibility interface, never from pictures, a mirror or test ids.
class ControlReader(ABC):
    # Returns the control that holds all of the app window's content, as the system reports it now. Among its controls
    # are the window's own minimize, maximize and close buttons, whether the system or the app draws them, each a
    # BUTTON that the driver names Minimize, Maximize or Close from an identity of the button that does not change
    # with the app's language, such as the Mac's AXMinimizeButton, AXZoomButton and AXCloseButton subroles. The maximize
    # button that the app draws has the name Restore while the window is maximized.
    @abstractmethod
    def read_controls(self) -> Control:
        pass
