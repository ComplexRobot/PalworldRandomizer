# Contract tests of the server of the published browser app, on a small publication.
import io
import unittest
from contextlib import redirect_stderr
from http.client import RemoteDisconnected
from unittest import mock

from browsers.publication_handler import PublicationHandler
from browsers.publication_server import PublicationServer
from fakes.fake_publication import PAGE, FakePublication, request


# The server on a small publication.
class PublicationServerTests(unittest.TestCase):
    # Writes the publication.
    def setUp(self) -> None:
        self.files = FakePublication()
        self.addCleanup(self.files.remove)

    # A server of the publication.
    def plain_server(self) -> PublicationServer:
        server = PublicationServer(self.files.publication)
        self.addCleanup(server.stop)
        return server

    # The files lie under the subpath, each with the type a browser requires, and the page is the published one.
    def test_the_publication_is_served_under_the_subpath(self) -> None:
        server = self.plain_server()

        self.assertEqual((200, "text/html", PAGE), request(server.address))
        self.assertEqual((200, "text/javascript", b"start();"), request(server.address + "Host.js"))
        self.assertEqual(("/PalworldRandomizer/", "/PalworldRandomizer/Host.js"), server.paths)

    # A path outside the subpath gives 404 and is kept among the paths.
    def test_a_path_outside_the_subpath_gives_404(self) -> None:
        server = self.plain_server()

        self.assertEqual(404, request(server.address.replace("PalworldRandomizer/", "Host.js"))[0])
        self.assertEqual(("/Host.js",), server.paths)

    # The server starts without a look for the name of the computer, which takes 35 seconds on macOS.
    def test_the_start_looks_for_no_name(self) -> None:
        with mock.patch("socket.getfqdn", side_effect=AssertionError("a look for the name")):
            self.plain_server()

    # The server prints nothing when the browser closes the connection during an answer, and prints every other error.
    def test_a_closed_connection_prints_no_error(self) -> None:
        server = self.plain_server()

        for error, is_printed in ((BrokenPipeError, False), (ConnectionResetError, False),
            (ConnectionAbortedError, False), (PermissionError, True)):
            with (self.subTest(error.__name__), redirect_stderr(io.StringIO()) as printed,
                mock.patch.object(PublicationHandler, "send_head", side_effect=error)):
                self.assertRaises(RemoteDisconnected, request, server.address)
                self.assertEqual(is_printed, error.__name__ in printed.getvalue())
