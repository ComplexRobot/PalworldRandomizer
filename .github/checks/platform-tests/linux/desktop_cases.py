# Runs the shared cases on the published desktop app that PALWORLD_EXECUTABLE names, with real input through XTEST,
# live reads of the X server and the AT-SPI bus and xmessage as the other window, in the Linux session that
# linux_session.sh started and names in the first argument. Exits with the runner's exit code.
import os
import sys
from pathlib import Path

from cases.operating_system import OperatingSystem
from cases.runner import CaseRunner
from cases.target_profile import TargetProfile
from driver.clock import Clock
from linux.linux_target import linux_target
from linux.x11_other_window import X11OtherWindow
from linux.x_server import XServer

EXECUTABLE = Path(os.environ["PALWORLD_EXECUTABLE"])


# Runs every case of the Linux desktop app in the session and returns the runner's exit code.
def main(session: str) -> int:
    server = XServer()

    try:
        clock = Clock()
        profile = TargetProfile(f"Linux desktop in the {session} session", OperatingSystem.LINUX, None)
        return CaseRunner(profile, linux_target(server, EXECUTABLE, clock), clock, sys.stdout,
            X11OtherWindow(server, clock), None).run()
    finally:
        server.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
