# The web servers for the checks of the browser app. Each serves the published app under the same subpath, and all
# but one hold back, refuse or replace one of its files.
import functools
import os
import threading

from browsers.ordered_page_contents import OrderedPageContents
from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.publication_handler import PublicationHandler
from browsers.publication_server import PUBLICATION, PublicationServer
from browsers.reporting_handler import WORKER_PATH
from browsers.reporting_server import REPORT_SCRIPTS, reporting_server
from driver.clock import Clock

DOTNET_SCRIPT = "dotnet.js"

# The assembly of .NET that every other one needs, whose file name holds the hash of its content.
ASSEMBLY = "System.Private.CoreLib"

# The files that the UI needs: the first script of the page, and the script and the style sheet of the UI.
HOST_SCRIPT = "Host.js"
UI_FILES = (HOST_SCRIPT, "StartUI.js", "UI.css")

# A service worker that becomes active and answers no request, so that it isolates no page.
IDLE_WORKER = b"addEventListener('install', () => skipWaiting());"


# Answers as PublicationHandler does, but sets the event requested on a request for the script that starts .NET, and
# sends that script only once the event released is set.
class HeldDotnetHandler(PublicationHandler):
    # Answers the one request that the further arguments hold.
    def __init__(self, requested, released, *arguments, **options):
        self._requested = requested
        self._released = released
        super().__init__(*arguments, **options)

    # Sends the file. Reports a request for the script that starts .NET and waits for the release before it sends that.
    def send_file(self):
        if os.path.basename(self.path) == DOTNET_SCRIPT:
            self._requested.set()
            self._released.wait()

        return super().send_file()


# Answers as PublicationHandler does, but sends IDLE_WORKER in the place of the service worker's script.
class IdleWorkerHandler(PublicationHandler):
    # Sends IDLE_WORKER or the file.
    def send_file(self):
        if self.path != WORKER_PATH:
            return super().send_file()

        return self.send_content(IDLE_WORKER, "text/javascript")


# A server, started, that holds back the script that starts .NET until release_dotnet.
class HeldDotnetServer(PublicationServer):
    # Starts the server.
    def __init__(self):
        self._requested = threading.Event()
        self._released = threading.Event()
        super().__init__(PUBLICATION, handler=functools.partial(HeldDotnetHandler, self._requested, self._released))

    # Whether a page asks for the script that starts .NET within the seconds.
    def holds_dotnet(self, seconds):
        return self._requested.wait(seconds)

    # Sends the script that starts .NET from now on.
    def release_dotnet(self):
        self._released.set()


# The servers, started: app serves every file, without_worker answers 404 for the script of the service worker,
# idle_worker sends IDLE_WORKER in its place, held_dotnet and held_files hold back the script that starts .NET, each
# for one case, refused_dotnet answers 404 for that script and refused_assembly for ASSEMBLY, and refused_ui holds a
# server for each of UI_FILES that does so for that file. reported is a reporting_server, and page_contents brings
# contents into its page, of which only one may be open.
class Servers:
    # Starts the servers.
    def __init__(self):
        self.app = PublicationServer(PUBLICATION)
        self.without_worker = PublicationServer(PUBLICATION, frozenset({os.path.basename(WORKER_PATH)}))
        self.idle_worker = PublicationServer(PUBLICATION, handler=IdleWorkerHandler)
        self.held_dotnet = HeldDotnetServer()
        self.held_files = HeldDotnetServer()
        self.refused_dotnet = PublicationServer(PUBLICATION, frozenset({DOTNET_SCRIPT}))
        [assembly] = (PUBLICATION / "_framework").glob(f"{ASSEMBLY}.*.wasm")
        self.refused_assembly = PublicationServer(PUBLICATION, frozenset({assembly.name}))
        self.refused_ui = {name: PublicationServer(PUBLICATION, frozenset({name})) for name in UI_FILES}
        orders = PageOrders()
        reports = PageReports()
        self.reported = reporting_server(PUBLICATION, REPORT_SCRIPTS, reports, orders)
        self.page_contents = OrderedPageContents(orders, reports, Clock())
        self.all = (self.app, self.without_worker, self.idle_worker, self.held_dotnet, self.held_files,
            self.refused_dotnet, self.refused_assembly, self.reported, *self.refused_ui.values())

    # Sends the script that starts .NET also from the servers that hold it back.
    def release_dotnet(self):
        for server in (self.held_dotnet, self.held_files):
            server.release_dotnet()

    # Stops every server.
    def stop(self):
        for server in self.all:
            server.stop()
