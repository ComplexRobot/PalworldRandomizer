from dataclasses import replace

from driver.show_state import ShowState
from driver.window_reader import WindowReader
from driver.window_state import WindowState
from fakes.controls import APP_TITLE, APP_WINDOW


# Returns state, a visible window in the foreground, and notes each read in the events.
class FakeWindowReader(WindowReader):
    # Notes in the events.
    def __init__(self, events: list[str]) -> None:
        self._events = events
        self.state = WindowState(APP_TITLE, APP_WINDOW, True, True, ShowState.NORMAL)

    # Gives the window the foreground or takes it away.
    def set_foreground(self, foreground: bool) -> None:
        self.state = replace(self.state, foreground=foreground)

    # Notes the read and returns state.
    def read_window(self) -> WindowState:
        self._events.append("read window")
        return self.state
