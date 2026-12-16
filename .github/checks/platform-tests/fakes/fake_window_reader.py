from driver.rectangle import Rectangle
from driver.show_state import ShowState
from driver.window_reader import WindowReader
from driver.window_state import WindowState


# Returns state, a visible window in the foreground, and notes each read in the events.
class FakeWindowReader(WindowReader):
    # Notes in the events.
    def __init__(self, events: list[str]) -> None:
        self._events = events
        self.state = WindowState("Palworld Randomizer", Rectangle(40, 40, 900, 600), True, True, ShowState.NORMAL)

    # Notes the read and returns state.
    def read_window(self) -> WindowState:
        self._events.append("read window")
        return self.state
