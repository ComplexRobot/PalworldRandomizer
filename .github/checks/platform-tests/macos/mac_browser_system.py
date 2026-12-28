import plistlib
from pathlib import Path

from browsers.browser_driver import BrowserDriver
from browsers.browser_system import BrowserSystem
from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.input_device import InputDevice
from driver.screen_camera import ScreenCamera
from macos.accessibility import Accessibility
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.mac_browser_driver import mac_browser_driver
from macos.mac_other_window import MacOtherWindow
from macos.quartz_input_device import QuartzInputDevice

APPLICATION = Path("/Applications/Safari.app")

# The file in an application that describes it, and the key of its version there.
DESCRIPTION_FILE = Path("Contents", "Info.plist")
VERSION_KEY = "CFBundleShortVersionString"


# Safari on macOS, as part of the system.
class MacBrowserSystem(BrowserSystem):
    # BrowserSystem: macOS.
    @property
    def operating_system(self) -> OperatingSystem:
        return OperatingSystem.MACOS

    # BrowserSystem: the path of the application Safari. Fails for every other browser, which no test drives on macOS.
    def installed_executable(self, browser: Browser) -> Path:
        if browser != Browser.SAFARI:
            raise DriverError(f"no test drives {browser.value} on macOS")

        return APPLICATION

    # BrowserSystem: the version that the application names, such as "27.2".
    def version_of(self, executable: Path) -> str:
        try:
            return plistlib.loads((executable / DESCRIPTION_FILE).read_bytes())[VERSION_KEY]
        except (OSError, KeyError, plistlib.InvalidFileException) as error:
            raise DriverError(f"the version of {executable} could not be read: {error!r}") from error

    # BrowserSystem: the macOS driver.
    def driver(self, browser: Browser, blocks_storage: bool, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
        return mac_browser_driver(self.installed_executable(browser), blocks_storage, clock, camera)

    # BrowserSystem: input without the check of the driver, which refuses a press on the window of another program.
    def free_input_device(self, driver: BrowserDriver, clock: Clock) -> InputDevice:
        return QuartzInputDevice(CoreGraphics(CoreFoundation()), clock)

    # BrowserSystem: a window of the script runner of macOS, not open yet.
    def other_window(self, clock: Clock) -> OtherWindow:
        return MacOtherWindow(clock, Accessibility(CoreFoundation(), clock))
