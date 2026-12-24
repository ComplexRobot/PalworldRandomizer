from dataclasses import dataclass

from driver.window_state import WindowState


# The app window's state on macOS, with what decides whether the window is in the foreground.
@dataclass(frozen=True)
class MacWindowState(WindowState):
    focus: str
