from abc import ABC, abstractmethod

from driver.window_state import WindowState


# Reads the app window's state from the system's window manager.
class WindowReader(ABC):
    # Returns the app window's state as the system reports it now.
    @abstractmethod
    def read_window(self) -> WindowState:
        pass
