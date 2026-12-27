# Usage: python3 -B -W error .github/checks/platform-tests/browser_cases.py <Chrome, Firefox or Safari> <folder>
# Runs every shared platform test case that applies to the browser on the published browser app, in the browser that is
# installed on this system, with real keys and clicks, and then the checks of the app's start. Saves a picture of the
# screen at each failure in the folder. Run it from the repo's root with the browser publication and the page report
# scripts in their places and the packages psutil and Pillow installed, on Linux also PyGObject, Xlib and GTK 3, in the
# session that linux_session.sh starts with xfwm4. Exits 0 when at least one case ran and every case and check passed,
# else 1.
import sys
from collections.abc import Callable
from pathlib import Path

from browsers.browser_target import BrowserTarget, browser_target
from browsers.dotnet_start_checks import DotnetStartChecks
from browsers.page_loads import PageLoads
from browsers.reporting_handler import ReportingHandler
from browsers.start_checks import WORKER_SECONDS, StartChecks
from browsers.this_browser_system import this_browser_system
from cases.browser import Browser
from cases.runner import CaseRunner
from cases.shortcuts import TAB_MODIFIERS
from cases.supplies import Supplies
from cases.target_profile import TargetProfile
from driver.clock import Clock
from driver.pillow_camera import PillowCamera
from system_drag import SystemDrag

# The key with which, beside the modifier of the tabs, every browser loads the page again.
RELOAD_KEY = "r"


# Runs the cases and the checks of the start in the browser and returns the exit code.
def main(browser: Browser, pictures: Path) -> int:
    system = this_browser_system()
    executable = system.installed_executable(browser)
    profile = TargetProfile(f"{browser.value} on {system.operating_system.value}", system.operating_system, browser,
        system.version_of(executable))
    print(f"{profile.browser_text}, from {executable}", flush=True)
    clock = Clock()

    # The target of the browser, whose test server holds the script of the service worker back for the seconds and
    # answers through the handler.
    def target_of(blocks_storage: bool = False, worker_seconds: float = 0,
        handler: Callable[..., ReportingHandler] = ReportingHandler) -> BrowserTarget:
        return browser_target(system.driver(browser, blocks_storage, clock, PillowCamera(pictures)), clock,
            worker_seconds=worker_seconds, handler=handler)

    case_target = target_of()
    loads = PageLoads(case_target.reports, clock)
    reload_keys = (TAB_MODIFIERS[system.operating_system], RELOAD_KEY)
    supplies = Supplies(system.other_window(), case_target.key_observer,
        SystemDrag(system.free_input_device(case_target.driver, clock), case_target.driver.window_reader, clock),
        lambda session: loads.reload(session, reload_keys), case_target.page_contents)
    runner = CaseRunner(profile, case_target.target, clock, sys.stdout, supplies)
    passed = [runner.run() == 0,
        StartChecks(target_of(worker_seconds=WORKER_SECONDS), clock, sys.stdout).check_hard_reload(),
        StartChecks(target_of(blocks_storage=True), clock, sys.stdout).check_blocked_storage(),
        DotnetStartChecks(lambda handler: target_of(handler=handler), clock, sys.stdout).run()]
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main(Browser(sys.argv[1]), Path(sys.argv[2])))
