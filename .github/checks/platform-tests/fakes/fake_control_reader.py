from driver.control import Control
from driver.control_reader import ControlReader
from driver.driver_error import DriverError
from fakes.controls import button, content, tab


# Returns root, a window with one selected tab and the plus, and notes each read in the events. Raises error instead
# when it is set.
class FakeControlReader(ControlReader):
    # Notes in the events.
    def __init__(self, events: list[str]) -> None:
        self._events = events
        self.root = content(tab("New Tab", True), button("New tab"))
        self.error: DriverError | None = None

    # Notes the read and returns root, or raises error.
    def read_controls(self) -> Control:
        self._events.append("read controls")

        if self.error is not None:
            raise self.error

        return self.root
