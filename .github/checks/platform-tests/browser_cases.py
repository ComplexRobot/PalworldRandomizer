# Usage: python3 -B -W error .github/checks/platform-tests/browser_cases.py <Chrome, Firefox or Safari> <folder>
# Runs every shared platform test case that applies to the browser on the published browser app, in the browser that is
# installed on this system, with real keys and clicks, and then the checks of the app's start, of the choice of the game
# files, of the loading of their data, of the lists of the areas and the characters, of the files that the dialog offers
# and of Setup at the size of a phone and, on Windows, in a contrast theme. Saves a picture of the screen at each
# failure in the folder. Run it from the repo's root with the browser publication and the page report scripts in their
# places and the packages psutil and Pillow installed, on Linux also PyGObject, Xlib and GTK 3, in the session that
# linux_session.sh starts with xfwm4. Exits 0 when at least one case ran and every case and check passed, else 1.
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from browsers.browser_driver import BrowserDriver
from browsers.browser_system import BrowserSystem
from browsers.browser_target import BrowserTarget, browser_target
from browsers.contrast_checks import ContrastChecks
from browsers.dotnet_start_checks import DotnetStartChecks
from browsers.file_checks import FileChecks
from browsers.file_dialog import FileDialog
from browsers.file_filter_checks import FileFilterChecks
from browsers.game_data_checks import GameDataChecks
from browsers.later_visit_checks import LaterVisitChecks
from browsers.member_list_checks import MemberListChecks
from browsers.page_loads import PageLoads
from browsers.phone_checks import PhoneChecks
from browsers.reporting_handler import ReportingHandler
from browsers.small_window_launcher import SmallWindowLauncher
from browsers.start_checks import WORKER_SECONDS, StartChecks
from browsers.this_browser_system import this_browser_system
from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.runner import CaseRunner
from cases.shortcuts import RELOAD_KEY, TAB_MODIFIERS
from cases.supplies import Supplies
from cases.target_profile import TargetProfile
from driver.clock import Clock
from driver.pillow_camera import PillowCamera
from driver.screen_picture import take_picture
from system_drag import SystemDrag


# Runs the cases, the checks of the start and those of the game files in the browser and returns the exit code.
def main(browser: Browser, pictures: Path) -> int:
    system = this_browser_system()
    executable = system.installed_executable(browser)
    profile = TargetProfile(f"{browser.value} on {system.operating_system.value}", system.operating_system, browser,
        system.version_of(executable))
    print(f"{profile.browser_text}, from {executable}", flush=True)
    clock = Clock()

    # The target of the browser, whose test server holds the script of the service worker back for the seconds and
    # answers through the handler.
    def target_of(blocks_storage: bool = False, worker_seconds: float = 0, plants_files: bool = True,
        handler: Callable[..., ReportingHandler] = ReportingHandler) -> BrowserTarget:
        return browser_target(system.driver(browser, blocks_storage, clock, PillowCamera(pictures)), clock,
            worker_seconds=worker_seconds, plants_files=plants_files, handler=handler)

    # Only Chrome gives the page what it needs to read a file again on a later visit.
    keeps_files = browser == Browser.CHROME
    case_target = target_of()
    runner = CaseRunner(profile, case_target.target, clock, sys.stdout, supplies_of(system, case_target, clock))
    passed = [runner.run() == 0,
        StartChecks(target_of(worker_seconds=WORKER_SECONDS), clock, sys.stdout).check_hard_reload(),
        StartChecks(target_of(blocks_storage=True), clock, sys.stdout).check_blocked_storage(),
        DotnetStartChecks(lambda handler: target_of(handler=handler), clock, sys.stdout).run(),
        check_files(keeps_files, system, target_of(plants_files=False), clock),
        check_game_data(keeps_files, system, target_of(plants_files=False), clock),
        check_member_lists(keeps_files, system, profile, target_of(plants_files=False), clock),
        check_file_filter(system, target_of(plants_files=False), clock),
        check_phone(system, profile, clock, PillowCamera(pictures))]

    # Chrome alone opens no dialog in a small window, for the same reason on every system.
    if browser == Browser.CHROME and system.operating_system == OperatingSystem.LINUX:
        small = small_driver(system, browser, clock, PillowCamera(pictures))
        passed.append(file_checks(system, browser_target(small, clock), clock).check_small_window())

    # On the other systems no contrast theme of the system reaches the page.
    if system.operating_system == OperatingSystem.WINDOWS:
        passed.append(check_contrast(system, target_of(plants_files=False), clock))

    return 0 if all(passed) else 1


# The driver of the browser, whose window can be small. That of Chrome then has no tabs, because Chrome makes no window
# with tabs less than 500 pixels wide.
def small_driver(system: BrowserSystem, browser: Browser, clock: Clock, camera: PillowCamera) -> BrowserDriver:
    driver = system.driver(browser, False, clock, camera)
    return replace(driver, launcher=SmallWindowLauncher(driver.launcher)) if browser == Browser.CHROME else driver


# What the system supplies to the cases beside the target.
def supplies_of(system: BrowserSystem, target: BrowserTarget, clock: Clock) -> Supplies:
    loads = PageLoads(target.reports, clock)
    reload_keys = (TAB_MODIFIERS[system.operating_system], RELOAD_KEY)
    return Supplies(system.other_window(clock), target.key_observer,
        SystemDrag(system.free_input_device(target.driver, clock), target.driver.window_reader, clock),
        lambda session: loads.reload(session, reload_keys), target.page_contents, take_picture, target.app_controls,
        target.page_storage)


# The checks of the choice of the game files on the target.
def file_checks(system: BrowserSystem, target: BrowserTarget, clock: Clock) -> FileChecks:
    supplies = supplies_of(system, target, clock)
    return FileChecks(target, dialog_of(system, target, clock), supplies.foreign_drag, supplies.reload, clock,
        sys.stdout)


# Runs the check of the game files that fits a browser which keeps files or not, on its target, which starts without
# remembered files. Returns whether it passed.
def check_files(keeps_files: bool, system: BrowserSystem, target: BrowserTarget, clock: Clock) -> bool:
    checks = file_checks(system, target, clock)
    return checks.check_remembered_files() if keeps_files else checks.check_files_of_one_visit()


# Runs the checks of the test and the loading of the game data on the target, which starts without remembered files, and
# in a browser that keeps files that of a later visit as well. Returns whether they passed.
def check_game_data(keeps_files: bool, system: BrowserSystem, target: BrowserTarget, clock: Clock) -> bool:
    dialog = dialog_of(system, target, clock)
    checks = GameDataChecks(target, keeps_files, take_picture, dialog, clock, sys.stdout)
    passed = [checks.check_loading(), checks.check_newest_files(), checks.check_updated_game()]

    if keeps_files:
        supplies = supplies_of(system, target, clock)
        visit = LaterVisitChecks(target, dialog, supplies.foreign_drag, supplies.reload, clock, sys.stdout)
        passed.append(visit.check_loading_after_the_question())

    return all(passed)


# Runs the check of the lists of the areas and the characters in the browser of the profile on the target, which starts
# without remembered files. Returns whether it passed.
def check_member_lists(keeps_files: bool, system: BrowserSystem, profile: TargetProfile, target: BrowserTarget,
    clock: Clock) -> bool:
    checks = MemberListChecks(target, keeps_files, take_picture, dialog_of(system, target, clock), clock, sys.stdout)
    return checks.check_lists(profile, supplies_of(system, target, clock))


# Runs the check of the files that the dialog offers on the target, which starts without remembered files. Returns
# whether it passed.
def check_file_filter(system: BrowserSystem, target: BrowserTarget, clock: Clock) -> bool:
    return FileFilterChecks(target, dialog_of(system, target, clock), clock, sys.stdout).check_archive_dialog()


# Runs the check of Setup at the size of a phone in the browser of the profile, which starts without remembered files.
# Returns whether it passed.
def check_phone(system: BrowserSystem, profile: TargetProfile, clock: Clock, camera: PillowCamera) -> bool:
    target = browser_target(small_driver(system, profile.browser, clock, camera), clock, plants_files=False)
    return PhoneChecks(target, profile, supplies_of(system, target, clock), clock, sys.stdout).check_setup()


# Runs the check of Setup in a contrast theme of Windows on the target, which starts without remembered files. Returns
# whether it passed.
def check_contrast(system: BrowserSystem, target: BrowserTarget, clock: Clock) -> bool:
    from windows.contrast_theme import contrast_theme
    checks = ContrastChecks(target, supplies_of(system, target, clock).foreign_drag, clock, sys.stdout)

    with contrast_theme(clock) as highlight:
        return checks.check_marks(highlight)


# The dialog of the system in which the user of the browser chooses a file.
def dialog_of(system: BrowserSystem, target: BrowserTarget, clock: Clock) -> FileDialog:
    return target.driver.file_dialog(system.free_input_device(target.driver, clock), target.reports,
        target.driver.window_reader, clock)


if __name__ == "__main__":
    sys.exit(main(Browser(sys.argv[1]), Path(sys.argv[2])))
