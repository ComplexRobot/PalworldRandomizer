import atexit
import shutil
import subprocess
from pathlib import Path

from browsers.browser_driver import BrowserDriver
from browsers.browser_programs import program_of
from browsers.browser_system import BrowserSystem
from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from cases.shortcut import Chord
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.key import Key
from driver.screen_camera import ScreenCamera
from linux.linux_browser_driver import linux_browser_driver
from linux.linux_other_window import LinuxOtherWindow
from linux.x_server import XServer

# The command that starts each browser.
COMMANDS = {Browser.CHROME: "google-chrome", Browser.FIREFOX: "firefox"}
VERSION_LIMIT_SECONDS = 60

# The chord with which each browser selects its last tab.
LAST_TAB_CHORDS: dict[Browser, Chord] = {Browser.CHROME: (Key.CONTROL, "9"), Browser.FIREFOX: (Key.ALT, "9")}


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
        try:
            words = subprocess.run([executable, "--version"], capture_output=True, check=True, text=True,
                timeout=VERSION_LIMIT_SECONDS).stdout.split()
        except (OSError, subprocess.SubprocessError) as error:
            raise DriverError(f"the version of {executable} could not be read: {error}") from error

        if not words:
            raise DriverError(f"{executable} names no version")

        return words[-1]

    # BrowserSystem: the Linux driver.
    def driver(self, browser: Browser, blocks_storage: bool, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
        program = program_of(browser, self.installed_executable(browser), blocks_storage)
        return linux_browser_driver(self._server, program, LAST_TAB_CHORDS[browser], clock, camera)

    # BrowserSystem: a plain window of the test process.
    def other_window(self) -> OtherWindow:
        return LinuxOtherWindow(self._server)
