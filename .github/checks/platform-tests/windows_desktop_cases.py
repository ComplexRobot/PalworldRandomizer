# Usage: python3 -B -W error .github/checks/platform-tests/windows_desktop_cases.py
# Runs every shared platform test case that applies to the Windows desktop app on the published desktop app, through
# CaseRunner with the Windows driver: real input through SendInput, the app window's state from the window manager, its
# controls from UI Automation and a pop-up window of this process as the other window. Run it from the repo's root
# after the desktop app is published for Windows. Exits 0 when every case passed, else 1.
import sys

from cases.operating_system import OperatingSystem
from cases.runner import CaseRunner
from cases.target_profile import TargetProfile
from driver.clock import Clock
from windows.windows_app_process import WindowsAppProcess
from windows.windows_other_window import WindowsOtherWindow
from windows.windows_target import PUBLISHED_EXECUTABLE, windows_target

PROFILE = TargetProfile("Windows desktop", OperatingSystem.WINDOWS, None)


# Runs the cases on the published desktop app and returns the runner's exit code.
def main() -> int:
    clock = Clock()
    target = windows_target(WindowsAppProcess(PUBLISHED_EXECUTABLE, clock), clock)
    return CaseRunner(PROFILE, target, clock, sys.stdout, WindowsOtherWindow(), None).run()


if __name__ == "__main__":
    sys.exit(main())
