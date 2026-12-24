from collections.abc import Iterator
from contextlib import ExitStack, contextmanager

from driver.driver_error import DriverError
from macos.accessibility import Accessibility, Element
from macos.accessibility_attributes import CHILDREN, ROLE, TITLE, VALUE, WINDOWS
from macos.core_graphics import OWNER_ID, OWNER_NAME, CoreGraphics

ALERT_OWNER = "UserNotificationCenter"
BUTTON = "AXButton"
READ = (ROLE, TITLE, VALUE)

# An element of an alert with its role, title and value, empty for an element that no longer exists.
type Part = tuple[Element, dict[str, object]]


# The alerts on the screen that macOS itself shows for an app or a process, each a window of the process
# UserNotificationCenter, read through the accessibility interface.
class SystemAlerts:
    # Finds the process in the window server's list and its windows through the accessibility calls.
    def __init__(self, accessibility: Accessibility, graphics: CoreGraphics) -> None:
        self._accessibility = accessibility
        self._graphics = graphics

    # The window of each alert, for the time of the block.
    @contextmanager
    def windows(self) -> Iterator[list[Element]]:
        with ExitStack() as read:
            owners = [read.enter_context(self._accessibility.application(process_id)) for process_id in self._owners()]
            yield [window for owner in owners for window in self._held(read, owner, WINDOWS)]

    # The number of alerts that hold the text.
    def count(self, text: str) -> int:
        with self._with_text(text) as alerts:
            return len(alerts)

    # Presses the button with the title on each alert that holds the text, and returns how many it pressed. Fails with
    # DriverError for such an alert without that button.
    def press(self, text: str, title: str) -> int:
        with self._with_text(text) as alerts:
            for parts in alerts:
                button = next((element for element, values in parts
                    if (values.get(ROLE), values.get(TITLE)) == (BUTTON, title)), None)

                if button is None:
                    raise DriverError(
                        f"an alert of {ALERT_OWNER} with the text {text!r} has no button titled {title!r}")

                self._accessibility.press(button)

            return len(alerts)

    # The parts of each alert that holds the text, for the time of the block.
    @contextmanager
    def _with_text(self, text: str) -> Iterator[list[list[Part]]]:
        with self.windows() as windows, ExitStack() as read:
            alerts = [[(child, self._read(child)) for child in self._held(read, window, CHILDREN)]
                for window in windows]
            yield [parts for parts in alerts if any(text in str(values.get(VALUE)) for _, values in parts)]

    # The ids of the processes of ALERT_OWNER that have a window on the screen.
    def _owners(self) -> set[int]:
        return {window[OWNER_ID] for window in self._graphics.windows_on_screen()
            if window.get(OWNER_NAME) == ALERT_OWNER and isinstance(window.get(OWNER_ID), int)}

    # The elements that the element holds in its attribute with the name, which stay valid until the reads end.
    def _held(self, read: ExitStack, element: Element, name: str) -> list[Element]:
        values = read.enter_context(self._accessibility.attributes(element, (name,)))
        found = values[name] if values else None
        return found if isinstance(found, list) else []

    # The element's role, title and value.
    def _read(self, element: Element) -> dict[str, object]:
        with self._accessibility.attributes(element, READ) as values:
            return dict(values or {})
