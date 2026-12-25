# Usage: python3 -B -W error .github/checks/platform-tests/mac_network_alert.py
# Presses Don't Allow on each Local Network alert on the screen, the alert in which macOS asks whether a process may
# find devices on local networks, and waits until none is left. Finds the alerts through the accessibility interface
# among the windows of the process that shows them, UserNotificationCenter: an alert is a window that holds a text
# with ALERT_TEXT. Passes when the screen shows no such alert, and once no alert is left GONE_SECONDS after the press.
# Fails, naming the cause, when an alert has no Don't Allow button, when the system refuses the Accessibility
# permission or a call fails, and when an alert is still on the screen GONE_SECONDS after the press.
import sys

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until
from macos.accessibility import Accessibility
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.system_alerts import ALERT_OWNER, SystemAlerts

ALERT_TEXT = "find devices on local networks"
DONT_ALLOW = "Don\u2019t Allow"
GONE_SECONDS = 10


# Presses Don't Allow on each alert and waits until none is left. Prints what it did, or the failure as an error.
def main() -> int:
    clock = Clock()
    core = CoreFoundation()
    alerts = SystemAlerts(Accessibility(core, clock), CoreGraphics(core))

    try:
        pressed = alerts.press(ALERT_TEXT, DONT_ALLOW)

        if not pressed:
            print(f"No Local Network alert of {ALERT_OWNER} is on the screen.")
            return 0

        wait_until(clock, f"press {DONT_ALLOW}", "no Local Network alert on the screen",
            lambda: alerts.count(ALERT_TEXT), lambda count: count == 0, GONE_SECONDS)
    except (DriverError, StepFailure) as failure:
        print(f"::error::The Local Network alert could not be dismissed: {failure}")
        return 1

    print(f"Pressed {DONT_ALLOW} on {pressed} Local Network alerts of {ALERT_OWNER}, and none is left on the screen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
