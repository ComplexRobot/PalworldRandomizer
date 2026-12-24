from pathlib import Path

from driver.app_data import error_log_path
from driver.clock import Clock
from driver.desktop_target import DesktopTarget
from driver.error_log import ErrorLog
from macos.accessibility import Accessibility
from macos.accessibility_control_reader import AccessibilityControlReader
from macos.app_kit import AppKit
from macos.app_only_input_device import AppOnlyInputDevice
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.launched_process import LaunchedProcess
from macos.mac_app_process import MacAppProcess
from macos.mac_window_reader import MacWindowReader

# The user defaults with which WebKit corrects and replaces typed text. With one of them on, a letter typed into a page
# makes the web process wait for the system's spelling check, and until that ends it answers no accessibility call.
TEXT_CHECKS = ("WebAutomaticSpellingCorrectionEnabled", "WebAutomaticTextReplacementEnabled",
    "WebAutomaticQuoteSubstitutionEnabled", "WebAutomaticDashSubstitutionEnabled")

# The arguments that turn the text checks off for one start of the app. macOS reads user defaults from arguments.
TEXT_CHECKS_OFF = tuple(part for name in TEXT_CHECKS for part in (f"-{name}", "NO"))


# The macOS driver for the published desktop app at the path, waiting on the clock.
def mac_target(executable: Path, clock: Clock) -> DesktopTarget:
    core = CoreFoundation()
    accessibility = Accessibility(core)
    graphics = CoreGraphics(core)
    process = LaunchedProcess(executable, TEXT_CHECKS_OFF)
    window = AppWindow(accessibility, core, process, clock)
    return DesktopTarget(AppOnlyInputDevice(graphics, clock, accessibility, process),
        AccessibilityControlReader(accessibility, core, window),
        MacWindowReader(accessibility, window, graphics, AppKit(), process),
        MacAppProcess(process, window, ErrorLog(error_log_path()), clock))
