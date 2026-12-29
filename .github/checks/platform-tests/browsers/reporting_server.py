import functools
from collections.abc import Callable
from pathlib import Path

from browsers.icons_report import ICONS_TAG
from browsers.order_source import OrderSource
from browsers.page_reports import PageReports
from browsers.planted_files import FILE_AS_HANDLE
from browsers.publication_server import PublicationServer
from browsers.reporting_handler import REPORT_FOLDER, ReportingHandler
from driver.driver_error import DriverError

# The scripts that the build compiles from PalworldRandomizer.DomRenderer, each at the path of its source. Those of
# PageReports are published nowhere, and the report script imports only from there and from Renderer. The job Browser
# start uploads both folders as the artifact page-report-scripts, which another job downloads to this folder.
REPORT_SCRIPTS = Path(".build", "Release", "PalworldRandomizer.DomRenderer", "obj", "scripts")

# The report script that the page loads, and the tag that loads it before every script of the page itself.
REPORT_SCRIPT = "PageReports/ReportPage.js"
HEAD = b"<head>"
REPORT_TAG = f'<script type="module" src="{REPORT_FOLDER}{REPORT_SCRIPT}"></script>'.encode()


# Starts a server of the publication whose copy of the app's page loads the report script from the folder of scripts,
# that hands the page's messages to the reports and that gives the page the orders. The page also holds ICONS_TAG. The
# server holds the script of the service worker back for worker_seconds and answers through the handler. With
# plants_files, the page also reads the files that PLANT_PAGE left in Safari. The files of the publication stay as they
# are. Fails when the page or the script is missing and when the page does not hold exactly one <head>.
def reporting_server(publication: Path, scripts: Path, reports: PageReports, orders: OrderSource,
    worker_seconds: float = 0, plants_files: bool = False,
    handler: Callable[..., ReportingHandler] = ReportingHandler) -> PublicationServer:
    page_file = publication / "index.html"

    for file in (page_file, scripts / REPORT_SCRIPT):
        if not file.is_file():
            raise DriverError(f"the test server needs the file {file}, which does not exist")

    page = page_file.read_bytes()

    if page.count(HEAD) != 1:
        raise DriverError(f"{page_file} holds {page.count(HEAD)} {HEAD.decode()} tags, and the report script needs one")

    tags = HEAD + REPORT_TAG + ICONS_TAG + (FILE_AS_HANDLE if plants_files else b"")
    return PublicationServer(publication,
        handler=functools.partial(handler, page.replace(HEAD, tags), scripts, reports, orders, worker_seconds))
