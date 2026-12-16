from dataclasses import dataclass

from driver.app_process import AppProcess
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.window_reader import WindowReader


# One system's driver for one way of running the app, such as the desktop app on macOS or Firefox on Linux.
@dataclass(frozen=True)
class Target:
    input_device: InputDevice
    control_reader: ControlReader
    window_reader: WindowReader
    app: AppProcess
