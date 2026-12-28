from typing import NamedTuple

from driver.app_messages import AppMessages
from driver.clock import Clock
from driver.control import Control
from driver.driver_error import DriverError
from driver.no_window_error import NoWindowError
from driver.point import Point
from driver.repeated_event import RepeatedEvent
from driver.synchronizer import wait_until
from windows import win32
from windows.shown_windows import shown_windows
from windows.windows_control_reader import WindowsControlReader
from windows.windows_input_device import WindowsInputDevice

# The class of the dialogs of the system.
DIALOG_CLASS = "#32770"

# The seconds in which a covered message has to come to the front, and those after which Windows is asked again.
FRONT_LIMIT_SECONDS = 2
FRONT_REPEAT_SECONDS = 0.5


# A window as a failed click names it.
class _FoundWindow(NamedTuple):
    handle: int
    title: str
    window_class: str


# The messages of the app with the process id, which are dialogs of the system.
class _WindowsMessages(AppMessages):
    # Reads and clicks the dialogs of the process.
    def __init__(self, process_id: int, clock: Clock) -> None:
        super().__init__(WindowsControlReader(self._dialog), WindowsInputDevice(clock), clock)
        self._process_id = process_id

    # AppMessages: brings the message to the front when another window lies over the button, as the terminal of a hosted
    # machine can. Windows refuses that to a program that has sent no input, so the pointer has to move first. Fails and
    # names the window over the button when it stays there.
    def _uncover(self, button: Control) -> None:
        message = self._dialog()
        request = RepeatedEvent(self._clock, lambda: win32.request_foreground(message), FRONT_REPEAT_SECONDS)

        # Whether the window is the message.
        def is_message(found: _FoundWindow) -> bool:
            return found.handle == message

        wait_until(self._clock, f"click {button.name!r} in the message", f"window {message} at the button",
            request.repeating_read(lambda: _window_at(button.bounds.center), is_message), is_message,
            FRONT_LIMIT_SECONDS)

    # The handle of the one dialog of the process. Fails with a NoWindowError when it shows none, and with a
    # DriverError when it shows more than one.
    def _dialog(self) -> int:
        dialogs = [handle for handle in shown_windows({self._process_id})
            if win32.window_class(handle) == DIALOG_CLASS]

        if not dialogs:
            raise NoWindowError("the app shows no message")

        if len(dialogs) > 1:
            raise DriverError(f"the app shows {len(dialogs)} messages")

        return dialogs[0]


# The messages of the app with the process id.
def windows_messages(process_id: int, clock: Clock) -> AppMessages:
    win32.use_physical_pixels()
    return _WindowsMessages(process_id, clock)


# The top-level window that takes a click at the point.
def _window_at(point: Point) -> _FoundWindow:
    handle = win32.window_at(point)
    return _FoundWindow(handle, win32.window_title(handle), win32.window_class(handle))
