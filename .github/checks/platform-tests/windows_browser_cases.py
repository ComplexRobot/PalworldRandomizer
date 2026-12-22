# Usage: python3 -B -W error .github/checks/platform-tests/windows_browser_cases.py <Chrome or Firefox> <folder>
# Runs every shared platform test case that applies to the browser on the published browser app, in the browser that is
# installed on this Windows system, with real keys and clicks. Saves a picture of the screen at each failure in the
# folder. Run it from the repo's root with the browser publication and the page report scripts in their places and the
# packages psutil and Pillow installed. Exits 0 when at least one case ran and every case passed, else 1.
import sys
from pathlib import Path

from browsers.browser_programs import BROWSER_PROGRAMS
from browsers.browser_target import browser_target
from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.runner import CaseRunner
from cases.target_profile import TargetProfile
from driver.clock import Clock
from driver.pillow_camera import PillowCamera
from windows.installed_browser import installed_executable, version_of
from windows.windows_browser_driver import windows_browser_driver
from windows.windows_other_window import WindowsOtherWindow


# Runs the cases in the browser and returns the runner's exit code.
def main(browser: Browser, pictures: Path) -> int:
    executable = installed_executable(browser)
    system = OperatingSystem.WINDOWS
    profile = TargetProfile(f"{browser.value} on {system.value}", system, browser, version_of(executable))
    print(f"{profile.browser_text}, from {executable}", flush=True)
    clock = Clock()
    driver = windows_browser_driver(BROWSER_PROGRAMS[browser](executable), clock, PillowCamera(pictures))
    built = browser_target(driver, clock)
    return CaseRunner(profile, built.target, clock, sys.stdout, WindowsOtherWindow(), built.key_observer).run()


if __name__ == "__main__":
    sys.exit(main(Browser(sys.argv[1]), Path(sys.argv[2])))
