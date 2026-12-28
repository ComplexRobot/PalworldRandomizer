from pathlib import Path

from browsers.browser_driver import BrowserDriver
from browsers.browser_programs import program_of
from browsers.browser_system import BrowserSystem
from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from driver.clock import Clock
from driver.screen_camera import ScreenCamera
from windows.installed_browser import installed_executable, version_of
from windows.windows_browser_driver import windows_browser_driver
from windows.windows_other_window import WindowsOtherWindow


# Chrome and Firefox on Windows.
class WindowsBrowserSystem(BrowserSystem):
    # BrowserSystem: Windows.
    @property
    def operating_system(self) -> OperatingSystem:
        return OperatingSystem.WINDOWS

    # BrowserSystem: the path that the browser's installer registered.
    def installed_executable(self, browser: Browser) -> Path:
        return installed_executable(browser)

    # BrowserSystem: the version among the details of the file.
    def version_of(self, executable: Path) -> str:
        return version_of(executable)

    # BrowserSystem: the Windows driver.
    def driver(self, browser: Browser, blocks_storage: bool, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
        return windows_browser_driver(program_of(browser, installed_executable(browser), blocks_storage), clock, camera)

    # BrowserSystem: a pop-up window of the test process.
    def other_window(self, clock: Clock) -> OtherWindow:
        return WindowsOtherWindow()
