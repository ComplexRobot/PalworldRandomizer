from driver.app_messages import AppMessages
from driver.clock import Clock

# The name of the only button of a message that asks nothing.
OK = "OK"


# The messages that the app shows outside of its page. Loads the driver only here, because Python has its libraries on
# macOS alone.
def app_messages(clock: Clock) -> AppMessages:
    from macos.mac_messages import mac_messages
    return mac_messages(clock)
