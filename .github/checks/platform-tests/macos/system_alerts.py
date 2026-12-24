from collections.abc import Iterator

from driver.driver_error import DriverError
from macos.accessibility import Accessibility, Element
from macos.accessibility_control_reader import CHILDREN, ROLE, TITLE, VALUE
from macos.app_window import WINDOWS
from macos.core_graphics import OWNER_ID, OWNER_NAME, CoreGraphics

ALERT_OWNER = "UserNotificationCenter"
BUTTON = "AXButton"
READ = (ROLE, TITLE, VALUE)


# The alerts on the screen that macOS itself shows for an app or a process and that hold a text, read through the
# accessibility interface.
class SystemAlerts:
    # Finds the alerts with the text through the window server's list and the accessibility calls, and answers them with
    # the button of the title.
    def __init__(self, accessibility: Accessibility, graphics: CoreGraphics, text: str, button: str) -> None:
        self._accessibility = accessibility
        self._graphics = graphics
        self._text = text
        self._button = button

    # Presses the button of each alert, and returns how many it pressed. Fails with DriverError for an alert without
    # that button.
    def press(self) -> int:
        pressed = 0

        for button in self._buttons():
            if button is None:
                raise DriverError(f"an alert of {ALERT_OWNER} with the text {self._text!r} has no button titled "
                    f"{self._button!r}")

            self._accessibility.press(button)
            pressed += 1

        return pressed

    # The number of alerts on the screen.
    def count(self) -> int:
        return sum(1 for _ in self._buttons())

    # The button of each alert, or None for an alert without it. Each button stays valid until the next is asked for.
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

    # The window's button, or None, when the window is an alert with the text, and nothing for any other window.
    def _button_of_alert(self, window: Element) -> Iterator[Element | None]:
        with self._accessibility.attributes(window, (CHILDREN,)) as values:
            children = [(child, self._read(child)) for child in _elements(values, CHILDREN)]

            if any(self._text in str(read.get(VALUE)) for _, read in children):
                yield next((child for child, read in children
                    if read.get(ROLE) == BUTTON and read.get(TITLE) == self._button), None)

    # The element's role, title and value, empty for an element that no longer exists.
    def _read(self, element: Element) -> dict[str, object]:
        with self._accessibility.attributes(element, READ) as values:
            return dict(values or {})


# The elements of the list attribute with the name among the values, none when the values or the list are missing.
def _elements(values: dict[str, object] | None, name: str) -> list[Element]:
    found = values.get(name) if values else None
    return found if isinstance(found, list) else []
