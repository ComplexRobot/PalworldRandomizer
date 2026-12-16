from pathlib import Path

from driver.clock import Clock
from driver.target import Target
from windows import win32
from windows.windows_app_process import WindowsAppProcess
from windows.windows_control_reader import WindowsControlReader
from windows.windows_input_device import WindowsInputDevice
from windows.windows_window_reader import WindowsWindowReader

PUBLISHED_EXECUTABLE = Path(".publish", "Windows", "PalworldRandomizer.Desktop.exe")


# The Windows driver for the app, whose readers read the app's window. Switches this process to physical pixels
# first, so that input, the window manager and UI Automation share one set of places on the screen.
def windows_target(app: WindowsAppProcess, clock: Clock) -> Target:
    win32.use_physical_pixels()
    return Target(WindowsInputDevice(clock), WindowsControlReader(app.window_handle),
        WindowsWindowReader(app.window_handle), app)
