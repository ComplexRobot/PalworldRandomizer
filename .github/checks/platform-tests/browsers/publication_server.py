import functools
import http.server
import threading
from collections.abc import Callable
from pathlib import Path

from browsers.publication_handler import SUBPATH, PublicationHandler

# The published browser app.
PUBLICATION = Path(".publish", "Browser", "wwwroot")

HOST = "127.0.0.1"


# A web server on 127.0.0.1 that serves the publication under SUBPATH, on a port the system picks, until it is stopped.
# Keeps the path of every request.
class PublicationServer:
    # Serves the folder through the handler, which refuses the file names.
    def __init__(self, publication: Path, refused: frozenset[str] = frozenset(),
        handler: Callable[..., PublicationHandler] = PublicationHandler) -> None:
        self.paths: list[str] = []
        self._server = http.server.ThreadingHTTPServer((HOST, 0),
            functools.partial(handler, self.paths, refused, directory=publication))
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        self.address = f"http://{HOST}:{self._server.server_address[1]}{SUBPATH}"

    # Stops serving and gives the port back.
    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
