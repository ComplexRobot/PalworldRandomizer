import functools
import http.server
import socketserver
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from browsers.publication_handler import SUBPATH, PublicationHandler

# The published browser app.
PUBLICATION = Path(".publish", "Browser", "wwwroot")

HOST = "127.0.0.1"

# The seconds after which the server looks whether it has to stop.
POLL_SECONDS = 0.05


# The web server of the publication. It lets as many connections wait as a page opens at once for its scripts and
# pictures, since Windows refuses a connection that finds no place in the queue. It does not look for the name of the
# computer, as HTTPServer does, because that takes 35 seconds on macOS and raises its alert about the local network.
class _PageServer(http.server.ThreadingHTTPServer):
    request_queue_size = 128

    # Binds the server to its address, which also serves as its name.
    def server_bind(self) -> None:
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    # Prints the error that ended the answer to a request, unless the browser closed the connection.
    def handle_error(self, request: object, client_address: object) -> None:
        if not isinstance(sys.exception(), ConnectionError):
            super().handle_error(request, client_address)


# A web server on 127.0.0.1 that serves the publication under SUBPATH, on a port the system picks, until it is stopped.
# Keeps the path of every request.
class PublicationServer:
    # Serves the folder through the handler, which refuses the file names.
    def __init__(self, publication: Path, refused: frozenset[str] = frozenset(),
        handler: Callable[..., PublicationHandler] = PublicationHandler) -> None:
        self._paths: list[str] = []
        self._server = _PageServer((HOST, 0),
            functools.partial(handler, self._paths, refused, directory=publication))
        threading.Thread(target=self._server.serve_forever, args=(POLL_SECONDS,), daemon=True).start()
        self.address = f"http://{HOST}:{self._server.server_address[1]}{SUBPATH}"

    # The path of every request so far.
    @property
    def paths(self) -> tuple[str, ...]:
        return tuple(self._paths)

    # Stops serving and gives the port back.
    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
