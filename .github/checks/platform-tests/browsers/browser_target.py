from dataclasses import dataclass
from pathlib import Path

from browsers.browser_app import BrowserApp
from browsers.browser_driver import BrowserDriver
from browsers.page_control_reader import PageControlReader
from browsers.page_key_observer import PageKeyObserver
from browsers.page_reports import PageReports
from browsers.publication_server import PUBLICATION
from browsers.reporting_server import REPORT_SCRIPTS
from cases.key_observer import KeyObserver
from driver.clock import Clock
from driver.target import Target


# The target and the key observer that CaseRunner takes for the app in one browser.
@dataclass(frozen=True)
class BrowserTarget:
    target: Target
    key_observer: KeyObserver


# The browser app of the publication in the browser of the driver, waiting on the clock.
def browser_target(driver: BrowserDriver, clock: Clock, publication: Path = PUBLICATION,
    scripts: Path = REPORT_SCRIPTS) -> BrowserTarget:
    reports = PageReports()
    page_controls = PageControlReader(driver.window_controls)
    app = BrowserApp(driver.launcher, page_controls, reports, clock, publication, scripts)
    return BrowserTarget(Target(driver.input_device, page_controls, driver.window_reader, app, driver.camera),
        PageKeyObserver(reports, clock, driver.describe_state, driver.unseen_chords))
