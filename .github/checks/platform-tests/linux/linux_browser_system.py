import atexit
import shutil
from pathlib import Path

from browsers.browser_driver import BrowserDriver
from browsers.browser_programs import program_of
from browsers.browser_system import BrowserSystem
from browsers.printed_version import printed_version
from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.key import Key
from driver.screen_camera import ScreenCamera
from linux.linux_browser_driver import linux_browser_driver
from linux.linux_other_window import LinuxOtherWindow
from linux.x_server import XServer

# The command that starts each browser.
COMMANDS = {Browser.CHROME: "google-chrome", Browser.FIREFOX: "firefox"}

# The modifier with which each browser selects a tab by its number.
TAB_NUMBER_MODIFIERS = {Browser.CHROME: Key.CONTROL, Browser.FIREFOX: Key.ALT}


# Chrome and Firefox on Linux.
class LinuxBrowserSystem(BrowserSystem):
    # Connects to the X server until the process ends.
    def __init__(self) -> None:
        self._server = XServer()
        atexit.register(self._server.close)

    # BrowserSystem: Linux.
    @property
    def operating_system(self) -> OperatingSystem:
        return OperatingSystem.LINUX

    # BrowserSystem: the command of the browser on the PATH.
    def installed_executable(self, browser: Browser) -> Path:
        path = shutil.which(COMMANDS[browser])

        if path is None:
            raise DriverError(f"{browser.value} is not installed: no command {COMMANDS[browser]}")

        return Path(path)

    # BrowserSystem: the last word that the executable prints for --version, as in "Mozilla Firefox 162.0".
    def version_of(self, executable: Path) -> str:
        return printed_version(executable, [executable, "--version"])

    # BrowserSystem: the Linux driver.
    def driver(self, browser: Browser, blocks_storage: bool, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
        program = program_of(browser, self.installed_executable(browser), blocks_storage)
        return linux_browser_driver(self._server, program, TAB_NUMBER_MODIFIERS[browser], clock, camera)

    # BrowserSystem: a plain window of the test process.
    def other_window(self, clock: Clock) -> OtherWindow:
        return LinuxOtherWindow(self._server)
