# Usage: python3 -B .github/checks/platform-tests/mac_window_title.py <process id>
# Reads the app window of the process with the id through the macOS driver's accessibility read of that process, and
# prints the window's title when the window server lists the window on the screen. desktop_start.sh runs it on macOS
# while the process runs. Prints why it read no title otherwise: the app has no standard window, gives no answer or
# shows the window off the screen. Exits REFUSED with the refusal's message when the system refuses this process the
# Accessibility permission, and 0 otherwise.
import sys

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.permission_refused import PermissionRefused
from driver.step_failure import StepFailure
from macos.accessibility import Accessibility
from macos.app_kit import AppKit
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.mac_window_reader import MacWindowReader
from macos.window_owner import WindowOwner

# The exit code for the refused Accessibility permission, which desktop_start.sh reads as the same number.
REFUSED = 3


# The process that desktop_start.sh started and watches, known by its id. Reports no exit code, because that script
# itself checks whether the process still runs.
class StartedProcess(WindowOwner):
    # Knows the process by the id.
    def __init__(self, process_id: int) -> None:
        self._process_id = process_id

    # The process id.
    @property
    def process_id(self) -> int:
        return self._process_id

    # None, because desktop_start.sh watches the process.
    def exit_code(self) -> int | None:
        return None


# Prints the title of the process's window when it is on the screen, or why the read found none.
def main(process_id: int) -> int:
    process = StartedProcess(process_id)
    core = CoreFoundation()
    accessibility = Accessibility(core)
    reader = MacWindowReader(accessibility, AppWindow(accessibility, core, process, Clock()), CoreGraphics(core),
        AppKit(), process)

    try:
        window = reader.read_window()
    except PermissionRefused as refusal:
        print(refusal)
        return REFUSED
    except (DriverError, StepFailure) as failure:
        print(failure)
        return 0

    print(window.title if window.visible else "a standard window that the window server lists off the screen")
    return 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1])))
