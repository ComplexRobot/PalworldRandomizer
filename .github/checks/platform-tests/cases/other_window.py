from abc import ABC, abstractmethod

from driver.rectangle import Rectangle


# A window of another app that a case opens over the app window, so that the system routes the pointer's release to
# that window, as when another window takes the mouse during a tab drag. A driver supplies it beside its Target.
class OtherWindow(ABC):
    # Opens the window over the area and brings it to the foreground, without touching the pointer's buttons.
    @abstractmethod
    def open_over(self, area: Rectangle) -> None:
        pass

    # Closes the window. Does nothing when it is not open.
    @abstractmethod
    def close(self) -> None:
        pass
