# Contract tests of the download of .NET for the live tests, from a server of the test.
import socket
import tempfile
import unittest
from pathlib import Path

from desktop.dotnet_archive import unpack_archive
from driver.driver_error import DriverError

LIMIT_SECONDS = 1


# The download of an archive.
class DotnetArchiveTests(unittest.TestCase):
    # A fault: the server takes the connection and never answers. The download ends after its limit and says so.
    def test_a_stalled_download_fails_after_its_limit(self) -> None:
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

        with socket.create_server(("127.0.0.1", 0)) as server:
            address = f"http://127.0.0.1:{server.getsockname()[1]}/dotnet.tar.gz"

            with self.assertRaisesRegex(DriverError, f"{address} could not be downloaded: .*timed out"):
                unpack_archive(address, folder, LIMIT_SECONDS)
