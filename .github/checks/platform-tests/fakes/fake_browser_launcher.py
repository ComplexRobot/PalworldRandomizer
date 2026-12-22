from collections.abc import Callable, Mapping

from browsers.browser_launcher import BrowserLauncher
from driver.driver_error import DriverError


# A browser that notes what it is asked in the events and runs from open to close. Opening it calls show with the
# address, as a browser loads the page. Closing it fails with close_error when that is set.
class FakeBrowserLauncher(BrowserLauncher):
    # Notes in the events.
    def __init__(self, events: list[str]) -> None:
        self._events = events
        self.show: Callable[[str], object] = lambda address: None
        self.running = False
        self.close_error: DriverError | None = None

    # Notes the start, runs and shows the page at the address.
    def open(self, address: str) -> None:
        self._events.append("open browser")
        self.running = True
        self.show(address)

    # Whether the browser runs.
    def is_running(self) -> bool:
        return self.running

    # One line of output.
    def logs(self) -> Mapping[str, str]:
        return {"browser": "opened"}

    # Notes the end and stops running, or fails with close_error.
    def close(self) -> None:
        self._events.append("close browser")
        self.running = False

        if self.close_error is not None:
            raise self.close_error
