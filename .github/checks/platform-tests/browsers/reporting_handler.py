import io
import os
from pathlib import Path
from typing import BinaryIO

from browsers.page_reports import PageReports
from browsers.publication_handler import SUBPATH, PublicationHandler

# The folder below SUBPATH that holds the report script, and the address next to the script that takes its reports.
REPORT_FOLDER = "page-reports/"
REPORT_ADDRESS = f"{SUBPATH}{REPORT_FOLDER}reports"

# The paths in the publication that name the app's page.
PAGE_PATHS = ("/", "/index.html")


# Answers as PublicationHandler does, but sends the given page in the place of the app's page, serves the compiled
# report scripts under REPORT_FOLDER and hands each message sent to REPORT_ADDRESS to the reports.
class ReportingHandler(PublicationHandler):
    # Answers the one request that the further arguments hold.
    def __init__(self, page: bytes, scripts: Path, reports: PageReports, *arguments: object, **options: object) -> None:
        self._page = page
        self._scripts = scripts
        self._reports = reports
        super().__init__(*arguments, **options)

    # Sends the page, a report script or a file of the publication.
    def send_file(self) -> BinaryIO | None:
        path = self.path.split("?", 1)[0]

        if path in PAGE_PATHS:
            return self._send_page()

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

    # Sends the headers of the page and returns it.
    def _send_page(self) -> BinaryIO:
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(self._page)))
        self.end_headers()
        return io.BytesIO(self._page)
