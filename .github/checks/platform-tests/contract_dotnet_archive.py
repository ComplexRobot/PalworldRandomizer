# Contract tests of the download of .NET for the live tests, from a server of the test.
import shutil
import socket
import tempfile
import unittest
from pathlib import Path
from typing import BinaryIO

from browsers.publication_handler import PublicationHandler
from browsers.publication_server import PublicationServer
from desktop.dotnet_archive import unpack_archive
from driver.driver_error import DriverError

LIMIT_SECONDS = 1

# The name of the archive on the server, without its ending, and of the file in it.
ARCHIVE = "dotnet"
LIBRARY = "library.dll"


# Answers as PublicationHandler does, but breaks off its answer to the first request in the middle of the file.
class _BreakingHandler(PublicationHandler):
    # Copies the file to curl, or half of it for the first request.
    def copyfile(self, source: BinaryIO, outputfile: BinaryIO) -> None:
        if len(self._paths) > 1:
            super().copyfile(source, outputfile)
            return

        content = source.read()
        outputfile.write(content[:len(content) // 2])


# The download of an archive.
class DotnetArchiveTests(unittest.TestCase):
    # A fault: the server takes the connection and never answers. The download ends after its limit and says so.
    def test_a_stalled_download_fails_after_its_limit(self) -> None:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

        with socket.create_server(("127.0.0.1", 0)) as server:
            address = f"http://127.0.0.1:{server.getsockname()[1]}/dotnet.tar.gz"

            with self.assertRaisesRegex(DriverError, f"{address} could not be downloaded: .*timed out"):
                unpack_archive(address, folder, LIMIT_SECONDS)

    # A fault: the server breaks off its first answer in the middle of the archive. The next try gets the whole archive,
    # and its files are in the folder.
    def test_a_broken_download_is_tried_again(self) -> None:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))
        packed, served, unpacked = folder / "packed", folder / "served", folder / "unpacked"
        packed.mkdir()
        content = bytes(range(256)) * 100
        (packed / LIBRARY).write_bytes(content)
        name = Path(shutil.make_archive(str(served / ARCHIVE), "gztar", packed)).name
        server = PublicationServer(served, handler=_BreakingHandler)
        self.addCleanup(server.stop)

        unpack_archive(server.address + name, unpacked)

        self.assertEqual(content, (unpacked / LIBRARY).read_bytes())
        self.assertEqual(2, len(server.paths))
