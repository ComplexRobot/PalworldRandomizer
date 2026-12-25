from pathlib import Path

from driver.app_data import error_log_path
from driver.clock import Clock
from driver.desktop_target import DesktopTarget
from driver.error_log import ErrorLog
from driver.launched_process import LaunchedProcess
from windows import win32
from windows.windows_app_process import WindowsAppProcess
from windows.windows_control_reader import WindowsControlReader
from windows.windows_input_device import WindowsInputDevice
from windows.windows_window_reader import WindowsWindowReader


# The Windows driver for the desktop app at the executable, whose readers read the app's window. Switches this process
# to physical pixels first, so that input, the window manager and UI Automation share one set of places on the screen.
def windows_target(executable: Path, clock: Clock) -> DesktopTarget[WindowsAppProcess]:
    win32.use_physical_pixels()
    device = WindowsInputDevice(clock)
    app = WindowsAppProcess(LaunchedProcess(executable), ErrorLog(error_log_path()), device, clock)
    return DesktopTarget(device, WindowsControlReader(app.window_handle), WindowsWindowReader(app.window_handle), app,
        describe_freeze=app.describe_freeze)
