import os
import tempfile
from pathlib import Path

from driver.clock import Clock
from driver.target import Target
from linux.accessible_frames import AccessibleFrames
from linux.app_windows import AppWindows
from linux.atspi_control_reader import AtspiControlReader
from linux.linux_app_process import LinuxAppProcess
from linux.mutter_input_device import MutterInputDevice, has_mutter_pointer
from linux.x11_window_reader import X11WindowReader
from linux.x_server import XServer
from linux.xtest_input_device import XTestInputDevice

APP_DATA_FOLDER = "Palworld-Randomizer"
ERROR_LOG_NAME = "error-log.txt"
OUTPUT_NAME = "palworld-randomizer-output.txt"


# The app's error log: error-log.txt in the app's folder in the user's data folder, which .NET takes from
# XDG_DATA_HOME, or from ~/.local/share when that is not set.
def error_log_path() -> Path:
    data = os.environ.get("XDG_DATA_HOME")
    return (Path(data) if data else Path.home() / ".local" / "share") / APP_DATA_FOLDER / ERROR_LOG_NAME


# The Linux driver for the desktop app at the executable: input and window state through the X server, under Mutter the
# pointer through Mutter, and controls from the accessibility bus. A start waits until the app shows its one window and
# has its one frame on the bus. The app's output goes to a file in the temporary folder.
def linux_target(server: XServer, executable: Path, clock: Clock) -> Target:
    windows = AppWindows(server)
    frames = AccessibleFrames()
    app = LinuxAppProcess(executable, error_log_path(), Path(tempfile.gettempdir()) / OUTPUT_NAME, clock,
        lambda process_id: windows.shows_one(process_id) and frames.has_one(process_id))
    device = MutterInputDevice(server, clock) if has_mutter_pointer() else XTestInputDevice(server, clock)
    return Target(device, AtspiControlReader(frames, app), X11WindowReader(server, windows, app),
        app)
