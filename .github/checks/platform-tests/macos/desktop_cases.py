# Usage: APP=<executable> python3 -B -W error -m macos.desktop_cases, run in .github/checks/platform-tests
# Runs every case of the shared catalog for the macOS desktop app on the published executable at the path in APP,
# through CaseRunner, with the macOS driver's real input and live accessibility reads and a TextEdit window as the
# other window. Exits with the runner's exit code.
import os
import sys
from pathlib import Path

from cases.operating_system import OperatingSystem
from cases.runner import CaseRunner
from cases.target_profile import TargetProfile
from driver.clock import Clock
from macos.mac_desktop import mac_desktop
from macos.text_edit_window import TextEditWindow

EXECUTABLE = Path(os.environ["APP"])
PROFILE = TargetProfile("macOS desktop", OperatingSystem.MACOS, None)


# Runs the cases on the app and returns the runner's exit code.
def main() -> int:
    clock = Clock()
    target = mac_desktop(EXECUTABLE, clock).target
    return CaseRunner(PROFILE, target, clock, sys.stdout, TextEditWindow(clock), None).run()


if __name__ == "__main__":
    sys.exit(main())
