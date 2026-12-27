import os
import socket
import struct
import sys
import threading
import time
from fnmatch import fnmatch
from typing import BinaryIO

from browsers.dotnet_fault import DotnetFault
from browsers.reporting_handler import ReportingHandler
from driver.systems import WINDOWS

# The names of the script that starts .NET and of its WebAssembly file, whose name holds the hash of its content.
SCRIPT = "dotnet.js"
WASM = "dotnet.native.*.wasm"

# The option of a socket that has its close break the connection, in the form that the system reads.
BREAK_AT_CLOSE = struct.pack("hh" if sys.platform == WINDOWS else "ii", 1, 0)

# The seconds between the first half of a file and the break, in which the browser reads that half. A break can drop
# what the browser has not read yet.
READ_SECONDS = 1


# Answers as ReportingHandler does, but answers a request for the file that the fault is about only once released is
# set, and then with the fault.
class FaultyDotnetHandler(ReportingHandler):
    # Answers the one request that the further arguments hold.
    def __init__(self, fault: DotnetFault, released: threading.Event, *arguments: object, **options: object) -> None:
        self._fault = fault
        self._released = released
        super().__init__(*arguments, **options)

    # Sends the file, or waits and sends the file of the fault, or 404 for a refused one.
    def send_file(self) -> BinaryIO | None:
        if self._is_faulty():
            self._released.wait()

            if self._fault is DotnetFault.REFUSED:
                self.send_error(404)
                return None

        return super().send_file()

    # Copies the file to the browser, or half of it before the connection breaks.
    def copyfile(self, source: BinaryIO, outputfile: BinaryIO) -> None:
        if self._fault is not DotnetFault.BROKEN or not self._is_faulty():
            super().copyfile(source, outputfile)
            return

        content = source.read()
        outputfile.write(content[:len(content) // 2])
        time.sleep(READ_SECONDS)
        self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, BREAK_AT_CLOSE)
        self.connection.close()

    # Whether the request is for the file that the fault is about.
    def _is_faulty(self) -> bool:
        return fnmatch(os.path.basename(self.path), WASM if self._fault is DotnetFault.BROKEN else SCRIPT)
