import sys

from desktop.desktop_system import DesktopSystem
from driver.clock import Clock
from driver.systems import MAC, WINDOWS


# The system that the tests run on. Loads its driver alone, because no other one runs here.
def this_system(clock: Clock) -> DesktopSystem:
    if sys.platform == WINDOWS:
        from desktop.windows_system import WindowsSystem
        return WindowsSystem(clock)

    if sys.platform == MAC:
        from desktop.mac_system import MacSystem
        return MacSystem(clock)

    from desktop.linux_system import LinuxSystem
    return LinuxSystem(clock)
