from collections.abc import Callable, Mapping
from contextlib import ExitStack
from pathlib import Path

from browsers.browser_launcher import BrowserLauncher
from browsers.order_source import OrderSource
from browsers.page_control_reader import shows_text_box
from browsers.page_reports import PageReports
from browsers.planted_files import PLANT_PATH
from browsers.publication_server import PublicationServer
from browsers.report_numbers import report_numbers
from browsers.reporting_handler import ReportingHandler
from browsers.reporting_server import reporting_server
from browsers.start_limits import START_SECONDS
from driver.app_process import AppProcess
from driver.clock import Clock
from driver.control_reader import ControlReader
from driver.synchronizer import Synchronizer


# The browser app in a real browser: the test server and the browser that shows its page. Its uncaught errors are those
# that the page reported.
class BrowserApp(AppProcess):
    # Serves the publication with the report scripts, the script of the service worker only after worker_seconds, opens
    # it with the launcher, reads the page's controls and reports, gives the page the orders and waits on the clock.
    # The server answers through the handler. With plants_files, the browser remembers both game files before the app
    # starts.
    def __init__(self, launcher: BrowserLauncher, page_controls: ControlReader, reports: PageReports,
        orders: OrderSource, clock: Clock, publication: Path, scripts: Path, worker_seconds: float,
        plants_files: bool, handler: Callable[..., ReportingHandler]) -> None:
        self._launcher = launcher
        self._page_controls = page_controls
        self._reports = reports
        self._orders = orders
        self._clock = clock
        self._publication = publication
        self._scripts = scripts
        self._worker_seconds = worker_seconds
        self._plants_files = plants_files
        self._handler = handler
        self._server: PublicationServer | None = None

    # AppProcess: starts the server and the browser, and waits until the page's report script runs and the page shows a
    # text box, which it holds once the app drew its first window. Fails the step when the browser exits or the page
    # reports an error first. Prints the seconds that the browser and then the app took.
    def start(self) -> None:
        self._reports.clear()
        self._server = reporting_server(self._publication, self._scripts, self._reports, self._orders,
            self._worker_seconds, self._plants_files, self._handler)
        begun = self._clock.now()
        self._launcher.open(self._server.address + (PLANT_PATH if self._plants_files else ""))
        opened = self._clock.now()
        Synchronizer(self._clock, self).wait_until("start the app in the browser",
            "a page that reports to the tests and shows a text box", self._start_state,
            lambda state: all(state.values()), START_SECONDS)
        print(f"The browser opened in {opened - begun:.1f} s, and the app started {self._clock.now() - opened:.1f} s "
            "later.", flush=True)

    # AppProcess: whether the browser still runs.
    def is_running(self) -> bool:
        return self._launcher.is_running()

    # AppProcess: the errors the page reported since the start.
    def new_errors(self) -> tuple[str, ...]:
        return self._reports.errors()

    # AppProcess: the output of the browser's processes, the page's reports and their numbers.
    def logs(self) -> Mapping[str, str]:
        reports = self._reports.all()
        return {**self._launcher.logs(), "the page's reports": "\n".join(map(str, reports)),
            "the numbers of those reports": report_numbers(reports)}

    # AppProcess: closes the browser, then stops the server, also when the browser fails to close.
    def stop(self) -> None:
        with ExitStack() as cleanups:
            if self._server is not None:
                cleanups.callback(self._server.stop)
                self._server = None

            cleanups.callback(self._launcher.close)

    # How far the page is: whether its report script runs and whether it shows a text box.
    def _start_state(self) -> dict[str, bool]:
        return {
            "reports": bool(self._reports.starts()),
            "text box": shows_text_box(self._page_controls.read_controls()),
        }
