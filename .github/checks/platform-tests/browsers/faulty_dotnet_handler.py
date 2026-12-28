import os
import socket
import struct
import sys
import threading
import time
from fnmatch import fnmatch
from typing import BinaryIO

from browsers.dotnet_fault import DotnetFault
from browsers.file_request import FileRequest
from browsers.reporting_handler import ReportingHandler
from driver.systems import WINDOWS

# The names of the script that starts .NET and of its WebAssembly file, whose name holds the hash of its content.
DOTNET_SCRIPT = "dotnet.js"
WASM = "dotnet.native.*.wasm"

# The option of a socket that has its close break the connection, in the form that the system reads.
BREAK_AT_CLOSE = struct.pack("hh" if sys.platform == WINDOWS else "ii", 1, 0)

# The seconds between the first half of a file and the break, in which the browser reads that half. A break can drop
# what the browser has not read yet.
READ_SECONDS = 1


# Answers as ReportingHandler does, but answers a request for the file that the fault is about only once released is
# set, and then with the fault. Adds each request for that file to requests.
class FaultyDotnetHandler(ReportingHandler):
    # Answers the one request that the further arguments hold.
    def __init__(self, fault: DotnetFault, released: threading.Event, requests: list[FileRequest],
        *arguments: object, **options: object) -> None:
        self._fault = fault
        self._released = released
        self._requests = requests
        self._request: FileRequest | None = None
        super().__init__(*arguments, **options)

    # Answers the request, and notes it when the browser closes the connection before the end of the answer.
    def handle(self) -> None:
        try:
            super().handle()
        except ConnectionError as error:
            if self._request is not None:
                self._request.finish(f"the browser closed the connection, {error!r},")

            raise

    # Sends the file, or waits and sends the file of the fault, or 404 for a refused one.
    def send_file(self) -> BinaryIO | None:
        if not self._is_faulty():
            return super().send_file()

        self._request = FileRequest(os.path.basename(self.path))
        self._requests.append(self._request)
        self._released.wait()

        if self._fault is DotnetFault.REFUSED:
            self._request.finish("refused with 404")
            self.send_error(404)
            return None

        file = super().send_file()

        if file is None:
            self._request.finish("answered without the file")

        return file

    # Copies the file to the browser, or half of it before the connection breaks.
    def copyfile(self, source: BinaryIO, outputfile: BinaryIO) -> None:
        if self._request is None:
            super().copyfile(source, outputfile)
            return

        if self._fault is not DotnetFault.BROKEN:
            super().copyfile(source, outputfile)
            self._request.finish("sent whole")
            return

        content = source.read()
        half = len(content) // 2
        outputfile.write(content[:half])
        time.sleep(READ_SECONDS)
        self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, BREAK_AT_CLOSE)
        self._request.finish(f"connection broken after {half:,} of {len(content):,} bytes")
        self.connection.close()

    # Whether the request is for the file that the fault is about.
    def _is_faulty(self) -> bool:
        return fnmatch(os.path.basename(self.path), WASM if self._fault is DotnetFault.BROKEN else DOTNET_SCRIPT)
