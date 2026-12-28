from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from browsers.browser_app import BrowserApp
from browsers.browser_driver import BrowserDriver
from browsers.ordered_app_controls import OrderedAppControls
from browsers.ordered_page_contents import OrderedPageContents
from browsers.page_control_reader import PageControlReader
from browsers.page_key_observer import PageKeyObserver
from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.page_state_reader import PageStateReader
from browsers.publication_server import PUBLICATION
from browsers.reporting_handler import ReportingHandler
from browsers.reporting_server import REPORT_SCRIPTS
from cases.app_controls import AppControls
from cases.key_observer import KeyObserver
from cases.page_contents import PageContents
from driver.clock import Clock
from driver.target import Target


# The target, the key observer, the contents of the page and the reader of its controls that CaseRunner takes for the
# app in one browser, the reports of its page and the driver of the browser.
@dataclass(frozen=True)
class BrowserTarget:
    target: Target
    key_observer: KeyObserver
    page_contents: PageContents
    app_controls: AppControls
    reports: PageReports
    driver: BrowserDriver


# The browser app of the publication in the browser of the driver, waiting on the clock. The test server holds the
# script of the service worker back for worker_seconds and answers through the handler. The browser remembers both game
# files before the app starts, as on a later visit, unless plants_files is false.
def browser_target(driver: BrowserDriver, clock: Clock, publication: Path = PUBLICATION,
    scripts: Path = REPORT_SCRIPTS, worker_seconds: float = 0, plants_files: bool = True,
    handler: Callable[..., ReportingHandler] = ReportingHandler) -> BrowserTarget:
    reports = PageReports()
    orders = PageOrders()
    page_controls = PageControlReader(driver.window_controls)
    app = BrowserApp(driver.launcher, page_controls, reports, orders, clock, publication, scripts, worker_seconds,
        plants_files, handler)
    return BrowserTarget(Target(driver.input_device, page_controls, driver.window_reader, app, driver.camera,
        describe_page=PageStateReader(orders, reports, clock, driver.describe_screen).read),
        PageKeyObserver(reports, clock, driver.describe_state, driver.unseen_chords),
        OrderedPageContents(orders, reports, clock), OrderedAppControls(orders, reports, clock), reports, driver)
