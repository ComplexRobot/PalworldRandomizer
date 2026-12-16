from dataclasses import dataclass

from driver.rectangle import Rectangle
from driver.show_state import ShowState


# The app window's state as the system's window manager reports it at one moment. Foreground is whether the system
# sends keys to this window.
@dataclass(frozen=True)
class WindowState:
    title: str
    bounds: Rectangle
    visible: bool
    foreground: bool
    show_state: ShowState
