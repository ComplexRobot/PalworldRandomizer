from collections.abc import Callable
from dataclasses import dataclass

from driver.app_process import AppProcess
from driver.app_window_reader import AppWindowReader
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.page_account import PageAccount
from driver.screen_camera import ScreenCamera


# One system's driver for one way of running the app, such as the desktop app on macOS or Firefox on Linux.
@dataclass(frozen=True)
class Target:
    input_device: InputDevice
    control_reader: ControlReader
    window_reader: AppWindowReader
    app: AppProcess
    # Takes the picture that the evidence of a failed case names, or None when the driver takes none.
    camera: ScreenCamera | None = None
    # Says what the system tells of the app when it does not react, or None when the driver asks for nothing.
    describe_freeze: Callable[[], str] | None = None
    # Saves the state of the running app and returns the names of the files, or None when the driver saves none.
    save_state: Callable[[], str] | None = None
    # Asks the page of the app what it itself knows of its state, or None when the driver cannot ask it.
    describe_page: Callable[[], PageAccount] | None = None
