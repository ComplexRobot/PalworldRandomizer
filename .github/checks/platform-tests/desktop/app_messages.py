import sys
from collections.abc import Callable

from driver.app_messages import AppMessages
from driver.clock import Clock
from driver.systems import MAC, WINDOWS

# The name of the only button of a message that asks nothing.
OK = "OK"


# The messages that the app with the process id shows outside of its page. Loads the driver of the system alone, and
# hands defer what closes the connection that the driver opens on Linux.
def app_messages(process_id: int, clock: Clock, defer: Callable[..., object]) -> AppMessages:
    if sys.platform == WINDOWS:
        from windows.windows_messages import windows_messages
        return windows_messages(process_id, clock)

    if sys.platform == MAC:
        from macos.mac_messages import mac_messages
        return mac_messages(clock)

    from linux.linux_messages import linux_messages
    return linux_messages(process_id, clock, defer)
