from dataclasses import dataclass
from pathlib import Path

from driver.app_data import error_log_path
from driver.clock import Clock
from driver.target import Target
from macos.accessibility import Accessibility
from macos.accessibility_control_reader import AccessibilityControlReader
from macos.app_kit import AppKit
from macos.app_only_input_device import AppOnlyInputDevice
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.desktop_app import DesktopApp
from macos.error_log import ErrorLog
from macos.launched_process import LaunchedProcess
from macos.mac_window_reader import MacWindowReader

# The user defaults with which WebKit corrects and replaces typed text. With one of them on, a letter typed into a page
# makes the web process wait for the system's spelling check, and until that ends it answers no accessibility call.
TEXT_CHECKS = ("WebAutomaticSpellingCorrectionEnabled", "WebAutomaticTextReplacementEnabled",
    "WebAutomaticQuoteSubstitutionEnabled", "WebAutomaticDashSubstitutionEnabled")

# The arguments that turn the text checks off for one start of the app. macOS reads user defaults from arguments.
TEXT_CHECKS_OFF = tuple(part for name in TEXT_CHECKS for part in (f"-{name}", "NO"))


# The macOS driver for the published desktop app: the target a case runs on, with the parts of it that the driver's
# own tests also read and set directly.
@dataclass(frozen=True)
class MacDesktop:
    target: Target
    input_device: AppOnlyInputDevice
    app: DesktopApp
    process: LaunchedProcess
    window: AppWindow
    error_log: ErrorLog
    graphics: CoreGraphics
    app_kit: AppKit


# The macOS driver for the published desktop app at the path, waiting on the clock.
def mac_desktop(executable: Path, clock: Clock) -> MacDesktop:
    core = CoreFoundation()
    accessibility = Accessibility(core)
    graphics = CoreGraphics(core)
    app_kit = AppKit()
    process = LaunchedProcess(executable, TEXT_CHECKS_OFF)
    window = AppWindow(accessibility, core, process, clock)
    error_log = ErrorLog(error_log_path())
    input_device = AppOnlyInputDevice(graphics, clock, accessibility, process)
    app = DesktopApp(process, window, error_log, clock)
    target = Target(input_device, AccessibilityControlReader(accessibility, core, window),
        MacWindowReader(accessibility, window, graphics, app_kit, process), app)
    return MacDesktop(target, input_device, app, process, window, error_log, graphics, app_kit)
