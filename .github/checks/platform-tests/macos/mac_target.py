from pathlib import Path

from driver.app_data import error_log_path
from driver.clock import Clock
from driver.desktop_target import DesktopTarget
from driver.error_log import ErrorLog
from driver.launched_process import LaunchedProcess
from macos.accessibility import Accessibility
from macos.accessibility_control_reader import AccessibilityControlReader
from macos.app_only_input_device import AppOnlyInputDevice
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.mac_app_process import MacAppProcess
from macos.mac_window_reader import MacWindowReader
from macos.text_checks import TEXT_CHECKS_OFF


# The macOS driver for the published desktop app at the path, waiting on the clock.
def mac_target(executable: Path, clock: Clock) -> DesktopTarget[MacAppProcess]:
    core = CoreFoundation()
    accessibility = Accessibility(core, clock)
    graphics = CoreGraphics(core)
    process = LaunchedProcess(executable, TEXT_CHECKS_OFF)
    window = AppWindow(accessibility, core, process)
    return DesktopTarget(AppOnlyInputDevice(graphics, clock, accessibility, process),
        AccessibilityControlReader(accessibility, core, window),
        MacWindowReader(accessibility, window, graphics, process),
        MacAppProcess(process, window, ErrorLog(error_log_path()), clock))
