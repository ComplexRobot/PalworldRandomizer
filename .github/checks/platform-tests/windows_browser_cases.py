# Usage: python3 -B -W error .github/checks/platform-tests/windows_browser_cases.py <Chrome or Firefox> <folder>
# Runs every shared platform test case that applies to the browser on the published browser app, in the browser that is
# installed on this Windows system, with real keys and clicks, and then the checks of the app's start. Saves a picture
# of the screen at each failure in the folder. Run it from the repo's root with the browser publication and the page
# report scripts in their places and the packages psutil and Pillow installed. Exits 0 when at least one case ran and
# every case and check passed, else 1.
import sys
from pathlib import Path

from browsers.browser_program import BrowserProgram
from browsers.browser_programs import BROWSER_PROGRAMS, with_blocked_storage
from browsers.browser_target import BrowserTarget, browser_target
from browsers.start_checks import WORKER_SECONDS, StartChecks
from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.runner import CaseRunner
from cases.target_profile import TargetProfile
from driver.clock import Clock
from driver.pillow_camera import PillowCamera
from windows.installed_browser import installed_executable, version_of
from windows.windows_browser_driver import windows_browser_driver
from windows.windows_other_window import WindowsOtherWindow


# Runs the cases and the checks of the start in the browser and returns the exit code.
def main(browser: Browser, pictures: Path) -> int:
    executable = installed_executable(browser)
    system = OperatingSystem.WINDOWS
    profile = TargetProfile(f"{browser.value} on {system.value}", system, browser, version_of(executable))
    print(f"{profile.browser_text}, from {executable}", flush=True)
    clock = Clock()

    # The target that drives the program, with the script of the service worker held back for the seconds.
    def target_of(program: BrowserProgram, worker_seconds: float = 0) -> BrowserTarget:
        return browser_target(windows_browser_driver(program, clock, PillowCamera(pictures)), clock,
            worker_seconds=worker_seconds)

    built = target_of(BROWSER_PROGRAMS[browser](executable))
    slow = target_of(BROWSER_PROGRAMS[browser](executable), WORKER_SECONDS)
    blocked = target_of(with_blocked_storage(browser, executable))
    runner = CaseRunner(profile, built.target, clock, sys.stdout, WindowsOtherWindow(), built.key_observer)
    passed = [runner.run() == 0, StartChecks(slow, clock, sys.stdout).check_hard_reload(),
        StartChecks(blocked, clock, sys.stdout).check_blocked_storage()]
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main(Browser(sys.argv[1]), Path(sys.argv[2])))
