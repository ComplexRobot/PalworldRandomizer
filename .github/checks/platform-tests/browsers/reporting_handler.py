import os
import time
from pathlib import Path
from typing import BinaryIO

from browsers.order_source import OrderSource
from browsers.page_reports import PageReports
from browsers.publication_handler import SUBPATH, PublicationHandler

# The folder below SUBPATH that holds the compiled scripts, the address in it that takes the reports, and the path in
# the publication that gives the present order.
REPORT_FOLDER = "page-reports/"
REPORT_ADDRESS = f"{SUBPATH}{REPORT_FOLDER}reports"
ORDER_PATH = f"/{REPORT_FOLDER}order"

# The paths in the publication that name the app's page.
PAGE_PATHS = ("/", "/index.html")

# The path in the publication of the script of the app's service worker.
WORKER_PATH = "/IsolationWorker.js"


# Answers as PublicationHandler does, but sends the given page in the place of the app's page, serves the compiled
# scripts under REPORT_FOLDER, hands each message sent to REPORT_ADDRESS to the reports and gives the present one of the
# orders at ORDER_PATH. Holds the script of the service worker back for worker_seconds.
class ReportingHandler(PublicationHandler):
    # Answers the one request that the further arguments hold.
    def __init__(self, page: bytes, scripts: Path, reports: PageReports, orders: OrderSource, worker_seconds: float,
        *arguments: object, **options: object) -> None:
        self._page = page
        self._scripts = scripts
        self._reports = reports
        self._orders = orders
        self._worker_seconds = worker_seconds
        super().__init__(*arguments, **options)

    # Sends the page, the present order, a compiled script or a file of the publication.
    def send_file(self) -> BinaryIO | None:
        path = self.path.split("?", 1)[0]

        if path in PAGE_PATHS:
            return self.send_content(self._page, "text/html")

        if path == ORDER_PATH:
            return self.send_content(self._orders.text.encode(), "application/json")

        if path == WORKER_PATH:
            time.sleep(self._worker_seconds)

        if path.startswith(f"/{REPORT_FOLDER}"):
            self.directory = os.fspath(self._scripts)
            self.path = "/" + path.removeprefix(f"/{REPORT_FOLDER}")

        return super().send_file()

    # Takes a message of the report script, which the script sends with the method report. Answers 200, since the app's
    # service worker makes no response of a 204, 400 when the message is no report and 404 at every other address.
    def do_report(self) -> None:
        message = self.rfile.read(int(self.headers["Content-Length"]))

        if self.path != REPORT_ADDRESS:
            self.send_error(404)
            return

        try:
            self._reports.receive(message.decode("utf-8", errors="replace"))
        except ValueError:
            self.send_error(400)
            return

        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()
