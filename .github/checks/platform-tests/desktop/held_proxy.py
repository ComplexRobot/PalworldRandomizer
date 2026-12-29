import contextlib
import functools
import socket
import socketserver
import sys
import threading
from collections.abc import Callable
from types import TracebackType
from typing import Self

HOST = "127.0.0.1"

# The seconds after which the server looks whether it has to stop.
POLL_SECONDS = 0.05

# The most bytes that one read takes.
PIECE = 65536

ANSWER = b"HTTP/1.1 200 Connection established\r\n\r\n"


# The server of the proxy. An app that ends leaves its connections open, for which the end of the server does not wait.
class _ProxyServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    block_on_close = False

    # Prints the error that ended a connection, unless one of its two sides closed it.
    def handle_error(self, request: object, client_address: object) -> None:
        if not isinstance(sys.exception(), ConnectionError):
            super().handle_error(request, client_address)


# One connection of an app, which asks for a server with CONNECT and then talks to that server through the proxy.
class _Tunnel(socketserver.StreamRequestHandler):
    # Answers once released is set, and calls arrived at each piece of data from the server.
    def __init__(self, released: threading.Event, arrived: Callable[[], None], *connection: object) -> None:
        self._released = released
        self._arrived = arrived
        super().__init__(*connection)

    # Joins the app with the server that it asks for until one of them closes the connection.
    def handle(self) -> None:
        _, address, _ = self.rfile.readline().decode("ascii").split()

        while self.rfile.readline().strip():
            pass

        self._released.wait()
        host, port = address.rsplit(":", 1)

        with socket.create_connection((host, int(port))) as server:
            self.wfile.write(ANSWER)
            threading.Thread(target=self._send_requests, args=(server,), daemon=True).start()

            while piece := server.recv(PIECE):
                self._arrived()
                self.connection.sendall(piece)

    # Passes what the app sends on to the server, and closes the connection when the app does.
    def _send_requests(self, server: socket.socket) -> None:
        with contextlib.suppress(OSError):
            while piece := self.connection.recv(PIECE):
                server.sendall(piece)

            server.shutdown(socket.SHUT_RDWR)


# A proxy on 127.0.0.1 for the HTTPS requests of an app, for the time of a with statement. It lets no request through
# before release, so that a test can get ready while the app waits for its download.
class HeldProxy:
    # Starts the proxy, which tells the time with now.
    def __init__(self, now: Callable[[], float]) -> None:
        self._now = now
        self._released = threading.Event()
        self._server = _ProxyServer((HOST, 0), functools.partial(_Tunnel, self._released, self._arrived))
        threading.Thread(target=self._server.serve_forever, args=(POLL_SECONDS,), daemon=True).start()
        self.address = f"http://{HOST}:{self._server.server_address[1]}"

        # The time at which the last data from a server came.
        self.last_arrival = now()

    # Gives the proxy to the with statement.
    def __enter__(self) -> Self:
        return self

    # Stops the proxy and gives its port back.
    def __exit__(self, kind: type[BaseException] | None, failure: BaseException | None,
        traceback: TracebackType | None) -> None:
        self._released.set()
        self._server.shutdown()
        self._server.server_close()

    # Lets each request through from now on.
    def release(self) -> None:
        self._released.set()

    # Notes that data from a server came.
    def _arrived(self) -> None:
        self.last_arrival = self._now()
