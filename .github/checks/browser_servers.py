# The web servers for the checks of the browser app. Each serves the published app under the same subpath, and all
# but one hold back, refuse or replace one of its files.
import functools
import os
import threading

from browsers.publication_handler import PublicationHandler
from browsers.publication_server import PUBLICATION, PublicationServer
from browsers.reporting_handler import WORKER_PATH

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


# The servers, started: app serves every file, without_worker answers 404 for the script of the service worker,
# idle_worker sends IDLE_WORKER in its place, held_dotnet holds back the script that starts .NET, refused_dotnet answers
# 404 for that script and refused_assembly for ASSEMBLY, and refused_ui holds a server for each of UI_FILES that does so
# for that file.
class Servers:
    # Starts the servers.
    def __init__(self):
        self._dotnet_requested = threading.Event()
        self._dotnet_released = threading.Event()
        self.app = PublicationServer(PUBLICATION)
        self.without_worker = PublicationServer(PUBLICATION, frozenset({os.path.basename(WORKER_PATH)}))
        self.idle_worker = PublicationServer(PUBLICATION, handler=IdleWorkerHandler)
        self.held_dotnet = PublicationServer(PUBLICATION,
            handler=functools.partial(HeldDotnetHandler, self._dotnet_requested, self._dotnet_released))
        self.refused_dotnet = PublicationServer(PUBLICATION, frozenset({DOTNET_SCRIPT}))
        [assembly] = (PUBLICATION / "_framework").glob(f"{ASSEMBLY}.*.wasm")
        self.refused_assembly = PublicationServer(PUBLICATION, frozenset({assembly.name}))
        self.refused_ui = {name: PublicationServer(PUBLICATION, frozenset({name})) for name in UI_FILES}
        self.all = (self.app, self.without_worker, self.idle_worker, self.held_dotnet, self.refused_dotnet,
            self.refused_assembly, *self.refused_ui.values())

    # Whether a page asks held_dotnet for the script that it holds back within the seconds.
    def holds_dotnet(self, seconds):
        return self._dotnet_requested.wait(seconds)

    # Lets held_dotnet send the script that starts .NET.
    def release_dotnet(self):
        self._dotnet_released.set()

    # Stops every server.
    def stop(self):
        for server in self.all:
            server.stop()
