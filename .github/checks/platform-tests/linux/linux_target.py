from pathlib import Path

from driver.app_data import error_log_path
from driver.clock import Clock
from driver.desktop_target import DesktopTarget
from driver.error_log import ErrorLog
from driver.launched_process import LaunchedProcess
from linux.accessible_windows import AccessibleWindows
from linux.app_windows import AppWindows
from linux.atspi_control_reader import AtspiControlReader
from linux.linux_app_process import LinuxAppProcess
from linux.mutter_input_device import MutterInputDevice, has_mutter_pointer
from linux.x11_window_reader import X11WindowReader
from linux.x_server import XServer
from linux.xtest_input_device import XTestInputDevice


# The Linux driver for the desktop app at the executable: input and window state through the X server, under Mutter the
# pointer through Mutter, and controls from the accessibility bus. A start waits until the app shows its one window and
# the bus lists it.
def linux_target(server: XServer, executable: Path, clock: Clock) -> DesktopTarget[LinuxAppProcess]:
    windows = AppWindows(server)
    accessible_windows = AccessibleWindows()
    app = LinuxAppProcess(LaunchedProcess(executable), ErrorLog(error_log_path()), clock,
        lambda process_id: windows.shows_one(process_id) and accessible_windows.has_one(process_id), windows)
    device = MutterInputDevice(server, clock) if has_mutter_pointer() else XTestInputDevice(server, clock)
    return DesktopTarget(device, AtspiControlReader(accessible_windows, app), X11WindowReader(server, windows, app),
        app)
