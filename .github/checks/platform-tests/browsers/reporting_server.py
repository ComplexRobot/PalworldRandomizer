import functools
import os
from pathlib import Path

from browsers.page_reports import PageReports
from browsers.publication_server import PublicationServer
from browsers.reporting_handler import REPORT_FOLDER, ReportingHandler
from driver.driver_error import DriverError

# The report scripts that the build compiles from PalworldRandomizer.DomRenderer/PageReports and publishes nowhere. The
# job Browser start uploads them as the artifact page-report-scripts, which another job downloads to this folder.
REPORT_SCRIPTS = Path(".build", "Release", "PalworldRandomizer.DomRenderer", "obj", "scripts", "PageReports")

# The report script that the page loads, and the tag that loads it before every script of the page itself.
REPORT_SCRIPT = "ReportPage.js"
HEAD = b"<head>"
REPORT_TAG = f'<script type="module" src="{REPORT_FOLDER}{REPORT_SCRIPT}"></script>'.encode()


# Starts a server of the publication whose copy of the app's page loads the report script from the folder of scripts,
# and that hands the page's messages to the reports. The files of the publication stay as they are. Fails when the page
# or the script is missing and when the page does not hold exactly one <head>.
def reporting_server(publication: Path, scripts: Path, reports: PageReports) -> PublicationServer:
    page_file = publication / "index.html"

    for file in (page_file, scripts / REPORT_SCRIPT):
        if not file.is_file():
            raise DriverError(f"the test server needs the file {file}, which does not exist")

    page = page_file.read_bytes()

    if page.count(HEAD) != 1:
        raise DriverError(f"{page_file} holds {page.count(HEAD)} {HEAD.decode()} tags, and the report script needs one")

    fault = os.environ.get("TRIAL_FAULT")
    tags = REPORT_TAG + (f'<meta name="trial-fault" content="{fault}">'.encode() if fault else b"")
    return PublicationServer(publication,
        handler=functools.partial(ReportingHandler, page.replace(HEAD, HEAD + tags), scripts, reports))
