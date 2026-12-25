from driver.app_messages import AppMessages
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.no_window_error import NoWindowError
from windows import win32
from windows.shown_windows import shown_windows
from windows.windows_control_reader import WindowsControlReader
from windows.windows_input_device import WindowsInputDevice

# The class of the dialogs of the system.
DIALOG_CLASS = "#32770"


# The messages of the app with the process id, which are dialogs of the system.
def windows_messages(process_id: int, clock: Clock) -> AppMessages:
    win32.use_physical_pixels()
    return AppMessages(WindowsControlReader(lambda: _dialog(process_id)), WindowsInputDevice(clock), clock)


# The handle of the one dialog of the process. Fails with a NoWindowError when it shows none, and with a DriverError
# when it shows more than one.
def _dialog(process_id: int) -> int:
    dialogs = [handle for handle in shown_windows({process_id}) if win32.window_class(handle) == DIALOG_CLASS]

    if not dialogs:
        raise NoWindowError("the app shows no message")

    if len(dialogs) > 1:
        raise DriverError(f"the app shows {len(dialogs)} messages")

    return dialogs[0]
