from abc import ABC, abstractmethod
from pathlib import Path

from browsers.browser_driver import BrowserDriver
from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from driver.clock import Clock
from driver.input_device import InputDevice
from driver.screen_camera import ScreenCamera


# What one system supplies to run the shared cases in the browsers that are installed on it.
class BrowserSystem(ABC):
    # The system.
    @property
    @abstractmethod
    def operating_system(self) -> OperatingSystem:
        pass

    # The path of the browser. Fails with DriverError when the browser is not installed.
    @abstractmethod
    def installed_executable(self, browser: Browser) -> Path:
        pass

    # The version that the executable names, such as "159.0.7812.60". Fails with DriverError when it names none.
    @abstractmethod
    def version_of(self, executable: Path) -> str:
        pass

    # A driver of the installed browser, which waits on the clock and whose camera takes the pictures of failed cases.
    # The browser blocks the storage of every site when blocks_storage is set.
    @abstractmethod
    def driver(self, browser: Browser, blocks_storage: bool, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
        pass

    # The input that also reaches the windows of other programs than the browser of the driver. It is the driver's own
    # unless the system overrides this, and waits on the clock.
    def free_input_device(self, driver: BrowserDriver, clock: Clock) -> InputDevice:
        return driver.input_device

    # A window of another app, not open yet, which waits on the clock.
    @abstractmethod
    def other_window(self, clock: Clock) -> OtherWindow:
        pass
