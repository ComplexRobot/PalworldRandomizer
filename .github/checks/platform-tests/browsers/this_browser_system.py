import sys

from browsers.browser_system import BrowserSystem
from driver import systems
from driver.driver_error import DriverError


# The browser system that this process runs on. Loads its modules alone, since those of another system need packages
# that are missing here. Fails when no browser is driven on this system.
def this_browser_system() -> BrowserSystem:
    match sys.platform:
        case systems.WINDOWS:
            from windows.windows_browser_system import WindowsBrowserSystem
            return WindowsBrowserSystem()
        case systems.LINUX:
            from linux.linux_browser_system import LinuxBrowserSystem
            return LinuxBrowserSystem()
        case systems.MAC:
            from macos.mac_browser_system import MacBrowserSystem
            return MacBrowserSystem()
        case _:
            raise DriverError(f"no browser is driven on {sys.platform}")
