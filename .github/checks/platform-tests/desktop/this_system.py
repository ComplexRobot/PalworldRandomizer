from desktop.desktop_system import DesktopSystem
from driver.clock import Clock


# The system that the tests run on. Loads its driver only here, because Python has its libraries on macOS alone.
def this_system(clock: Clock) -> DesktopSystem:
    from desktop.mac_system import MacSystem
    return MacSystem(clock)
