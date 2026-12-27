# Contract tests of the test server that refuses, breaks off or holds back a file of .NET, on a small publication.
import functools
import threading
import time
import unittest
from http.client import IncompleteRead

from browsers.dotnet_fault import DotnetFault
from browsers.faulty_dotnet_handler import SCRIPT, FaultyDotnetHandler
from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.reporting_server import reporting_server
from fakes.fake_publication import FakePublication, request

# The seconds after which a test releases the file of .NET.
HELD_SECONDS = 0.5

WASM = "dotnet.native.1a2b.wasm"


# The server with each fault.
class FaultyDotnetHandlerTests(unittest.TestCase):
    # Writes the publication with two files of .NET.
    def setUp(self) -> None:
        self.files = FakePublication()
        self.addCleanup(self.files.remove)
        self.contents = {SCRIPT: b"dotnet();", WASM: b"\0asm" * 1000}

        for name, content in self.contents.items():
            (self.files.publication / name).write_bytes(content)

    # The address of a server with the fault, which releases the file after HELD_SECONDS.
    def address(self, fault: DotnetFault) -> str:
        released = threading.Event()
        timer = threading.Timer(HELD_SECONDS, released.set)
        self.addCleanup(timer.join)
        server = reporting_server(self.files.publication, self.files.scripts, PageReports(), PageOrders(),
            handler=functools.partial(FaultyDotnetHandler, fault, released))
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

    # The script that starts .NET gets 404 once it is released, and the other files come whole and at once.
    def test_the_script_is_refused(self) -> None:
        address = self.address(DotnetFault.REFUSED)

        self.assertEqual(self.contents[WASM], request(address + WASM)[2])
        self.assertEqual(404, self.held_answer(address + SCRIPT)[0])

    # The connection breaks in the middle of the WebAssembly file, whose length the answer tells before.
    def test_the_connection_breaks_in_the_middle(self) -> None:
        address = self.address(DotnetFault.BROKEN)

        self.assertEqual(self.contents[SCRIPT], request(address + SCRIPT)[2])
        self.assertRaises((ConnectionError, IncompleteRead), request, address + WASM)

    # The script that starts .NET comes whole once it is released.
    def test_the_script_comes_late(self) -> None:
        self.assertEqual(self.contents[SCRIPT], self.held_answer(self.address(DotnetFault.LATE) + SCRIPT)[2])
