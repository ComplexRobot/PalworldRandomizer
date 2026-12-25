from dataclasses import dataclass

from driver.app_messages import AppMessages
from driver.clock import Clock
from linux.accessible_windows import AccessibleWindows
from linux.atspi import Atspi
from linux.atspi_control_reader import AtspiControlReader
from linux.x_server import XServer
from linux.xtest_input_device import XTestInputDevice


# An app that the test itself started, known by its process id.
@dataclass(frozen=True)
class _StartedApp:
    process_id: int


# The messages of the app with the process id, which are alerts of GTK.
def linux_messages(process_id: int, clock: Clock) -> AppMessages:
    reader = AtspiControlReader(AccessibleWindows(Atspi.Role.ALERT), _StartedApp(process_id))
    return AppMessages(reader, XTestInputDevice(XServer(), clock), clock)
