# Usage: python3 -B -W error .github/checks/platform-tests/mac_network_alert.py
# Presses Don't Allow on each Local Network alert on the screen, the alert in which macOS asks whether a process may
# find devices on local networks, and waits until none is left. Finds the alerts through the accessibility interface
# among the windows of the process that shows them, UserNotificationCenter: an alert is a window that holds a text
# with ALERT_TEXT. Passes when the screen shows no such alert, and once no alert is left GONE_SECONDS after the press.
# Fails, naming the cause, when an alert has no Don't Allow button, when the system refuses the Accessibility
# permission or a call fails, and when an alert is still on the screen GONE_SECONDS after the press.
import sys
from collections.abc import Iterator

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until
from macos.accessibility import Accessibility, Element
from macos.accessibility_control_reader import CHILDREN, ROLE, TITLE, VALUE
from macos.app_window import WINDOWS
from macos.core_foundation import CoreFoundation
from macos.core_graphics import OWNER_ID, OWNER_NAME, CoreGraphics

ALERT_OWNER = "UserNotificationCenter"
ALERT_TEXT = "find devices on local networks"
DONT_ALLOW = "Don\u2019t Allow"
BUTTON = "AXButton"
READ = (ROLE, TITLE, VALUE)
GONE_SECONDS = 10


# The Local Network alerts on the screen, read through the accessibility interface.
class LocalNetworkAlerts:
    # Reads the alerts through the accessibility calls and finds the process that shows them in the window server's
    # list.
    def __init__(self, accessibility: Accessibility, graphics: CoreGraphics) -> None:
        self._accessibility = accessibility
        self._graphics = graphics

    # Presses the Don't Allow button of each alert, and returns how many it pressed. Fails with DriverError for an
    # alert without that button.
    def press_dont_allow(self) -> int:
        pressed = 0

        for button in self._buttons():
            if button is None:
                raise DriverError(f"a Local Network alert of {ALERT_OWNER} has no button titled {DONT_ALLOW!r}")

            self._accessibility.press(button)
            pressed += 1

        return pressed

    # The number of alerts on the screen.
    def count(self) -> int:
        return sum(1 for _ in self._buttons())

    # The Don't Allow button of each alert, or None for an alert without one. Each button stays valid until the next
    # is asked for.
    def _buttons(self) -> Iterator[Element | None]:
        for process_id in self._alert_owners():
            with (self._accessibility.application(process_id) as application,
                self._accessibility.attributes(application, (WINDOWS,)) as values):
                for window in _elements(values, WINDOWS):
                    yield from self._button_of_alert(window)

    # The ids of the processes of ALERT_OWNER that have a window on the screen.
    def _alert_owners(self) -> set[int]:
        return {window[OWNER_ID] for window in self._graphics.windows_on_screen()
            if window.get(OWNER_NAME) == ALERT_OWNER and isinstance(window.get(OWNER_ID), int)}

    # The window's Don't Allow button, or None, when the window is an alert, and nothing for any other window.
    def _button_of_alert(self, window: Element) -> Iterator[Element | None]:
        with self._accessibility.attributes(window, (CHILDREN,)) as values:
            children = [(child, self._read(child)) for child in _elements(values, CHILDREN)]

            if any(ALERT_TEXT in str(read.get(VALUE)) for _, read in children):
                yield next((child for child, read in children
                    if read.get(ROLE) == BUTTON and read.get(TITLE) == DONT_ALLOW), None)

    # The element's role, title and value, empty for an element that no longer exists.
    def _read(self, element: Element) -> dict[str, object]:
        with self._accessibility.attributes(element, READ) as values:
            return dict(values or {})


# The elements of the list attribute with the name among the values, none when the values or the list are missing.
def _elements(values: dict[str, object] | None, name: str) -> list[Element]:
    found = values.get(name) if values else None
    return found if isinstance(found, list) else []


# Presses Don't Allow on each alert and waits until none is left. Prints what it did, or the failure as an error.
def main() -> int:
    core = CoreFoundation()
    alerts = LocalNetworkAlerts(Accessibility(core), CoreGraphics(core))

    try:
        pressed = alerts.press_dont_allow()

        if not pressed:
            print(f"No Local Network alert of {ALERT_OWNER} is on the screen.")
            return 0

        wait_until(Clock(), f"press {DONT_ALLOW}", "no Local Network alert on the screen", alerts.count,
            lambda count: count == 0, GONE_SECONDS, lambda: None)
    except (DriverError, StepFailure) as failure:
        print(f"::error::The Local Network alert could not be dismissed: {failure}")
        return 1

    print(f"Pressed {DONT_ALLOW} on {pressed} Local Network alerts of {ALERT_OWNER}, and none is left on the screen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
