from collections.abc import Iterator
from contextlib import ExitStack, contextmanager

from macos.accessibility import Accessibility, Element
from macos.app_window import WINDOWS
from macos.core_graphics import OWNER_ID, OWNER_NAME, CoreGraphics

ALERT_OWNER = "UserNotificationCenter"


# The alerts that macOS itself shows for an app, each a window of the process UserNotificationCenter.
class AlertWindows:
    # Finds the process in the window server's list and its windows through the accessibility calls.
    def __init__(self, accessibility: Accessibility, graphics: CoreGraphics) -> None:
        self._accessibility = accessibility
        self._graphics = graphics

    # The window of each alert on the screen, for the time of the block.
    @contextmanager
    def elements(self) -> Iterator[list[Element]]:
        with ExitStack() as read:
            yield [window for process_id in self._owners() for window in self._windows(read, process_id)]

    # The ids of the processes of ALERT_OWNER that have a window on the screen.
    def _owners(self) -> set[int]:
        return {window[OWNER_ID] for window in self._graphics.windows_on_screen()
            if window.get(OWNER_NAME) == ALERT_OWNER and isinstance(window.get(OWNER_ID), int)}

    # The windows of the process, which stay valid until the reads end.
    def _windows(self, read: ExitStack, process_id: int) -> list[Element]:
        application = read.enter_context(self._accessibility.application(process_id))
        values = read.enter_context(self._accessibility.attributes(application, (WINDOWS,)))
        found = values[WINDOWS] if values else None
        return found if isinstance(found, list) else []
