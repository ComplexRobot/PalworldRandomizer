# Contract tests of the test server that refuses, breaks off or holds back a file of .NET, on a small publication.
import functools
import re
import socket
import threading
import time
import unittest
from http.client import IncompleteRead
from urllib.parse import urlsplit

from browsers.dotnet_fault import DotnetFault
from browsers.faulty_dotnet_handler import BREAK_AT_CLOSE, DOTNET_SCRIPT, FaultyDotnetHandler
from browsers.file_request import FileRequest
from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.reporting_server import reporting_server
from driver.clock import Clock
from driver.synchronizer import wait_until
from fakes.fake_publication import FakePublication, request

# The seconds after which a test releases the file of .NET.
HELD_SECONDS = 0.5

# The seconds within which the server notes the end of an answer that a test has read.
NOTE_SECONDS = 10

WASM = "dotnet.native.1a2b.wasm"

# A time of day in the words of a request.
TIME = r"\d\d:\d\d:\d\d\.\d{3}Z"


# The server with each fault.
class FaultyDotnetHandlerTests(unittest.TestCase):
    # Writes the publication with two files of .NET.
    def setUp(self) -> None:
        self.files = FakePublication()
        self.addCleanup(self.files.remove)
        self.requests: list[FileRequest] = []
        self.contents = {DOTNET_SCRIPT: b"dotnet();", WASM: b"\0asm" * 1000}

        for name, content in self.contents.items():
            (self.files.publication / name).write_bytes(content)

    # The address of a server with the fault, which releases the file after HELD_SECONDS.
    def address(self, fault: DotnetFault) -> str:
        released = threading.Event()
        timer = threading.Timer(HELD_SECONDS, released.set)
        self.addCleanup(timer.join)
        server = reporting_server(self.files.publication, self.files.scripts, PageReports(), PageOrders(),
            handler=functools.partial(FaultyDotnetHandler, fault, released, self.requests))
        self.addCleanup(server.stop)
        timer.start()
        return server.address

    # Requires the answer to a request for the file to take at least half of HELD_SECONDS, because the time to the
    # release already runs before the request, and returns the answer.
    def held_answer(self, address: str) -> tuple[int, str | None, bytes]:
        start = time.monotonic()
        answer = request(address)
        self.assertGreaterEqual(time.monotonic() - start, HELD_SECONDS / 2)
        return answer

    # Requires the server to note one request for the file of the name alone, whose end matches the pattern.
    def require_one_request(self, name: str, end: str) -> None:
        pattern = re.compile(rf"{re.escape(name)}, asked for at {TIME}: {end} at {TIME}")
        wait_until(Clock(), "note the request", f"one request that matches {pattern.pattern}",
            lambda: [str(request) for request in self.requests],
            lambda requests: len(requests) == 1 and pattern.fullmatch(requests[0]) is not None, NOTE_SECONDS)

    # The script that starts .NET gets 404 once it is released, and the other files come whole and at once.
    def test_the_script_is_refused(self) -> None:
        address = self.address(DotnetFault.REFUSED)

        self.assertEqual(self.contents[WASM], request(address + WASM)[2])
        self.assertEqual(404, self.held_answer(address + DOTNET_SCRIPT)[0])
        self.require_one_request(DOTNET_SCRIPT, "refused with 404")

    # The connection breaks in the middle of the WebAssembly file, whose length the answer tells before.
    def test_the_connection_breaks_in_the_middle(self) -> None:
        address = self.address(DotnetFault.BROKEN)

        self.assertEqual(self.contents[DOTNET_SCRIPT], request(address + DOTNET_SCRIPT)[2])
        self.assertRaises((ConnectionError, IncompleteRead), request, address + WASM)
        self.require_one_request(WASM, "connection broken after 2,000 of 4,000 bytes")

    # The script that starts .NET comes whole once it is released.
    def test_the_script_comes_late(self) -> None:
        self.assertEqual(self.contents[DOTNET_SCRIPT],
            self.held_answer(self.address(DotnetFault.LATE) + DOTNET_SCRIPT)[2])
        self.require_one_request(DOTNET_SCRIPT, "sent whole")

    # A request has no end while the server holds the file back, and tells when the browser closes the connection.
    def test_the_browser_closes_the_connection(self) -> None:
        parts = urlsplit(self.address(DotnetFault.LATE) + DOTNET_SCRIPT)

        with socket.create_connection((parts.hostname, parts.port)) as connection:
            connection.sendall(f"GET {parts.path} HTTP/1.0\r\n\r\n".encode())
            wait_until(Clock(), "ask for the file", "a request without an end", lambda: list(map(str, self.requests)),
                lambda requests: len(requests) == 1 and requests[0].endswith(": no end yet"), HELD_SECONDS / 2)
            connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, BREAK_AT_CLOSE)

        self.require_one_request(DOTNET_SCRIPT, r"the browser closed the connection, \w+\(.*\),")
