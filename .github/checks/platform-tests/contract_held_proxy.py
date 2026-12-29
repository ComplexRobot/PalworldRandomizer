# Contract tests of the proxy that holds the download of an app, between a client and a server of the test.
import socket
import unittest

from desktop.held_proxy import ANSWER, HOST, HeldProxy

LIMIT_SECONDS = 10
REQUEST = b"request"
ANSWERS = (b"first", b"second")


# The proxy with a time that the test counts up, one for each question.
class HeldProxyTests(unittest.TestCase):
    # Starts a server and a proxy, and connects a client that asks the proxy for the server.
    def setUp(self) -> None:
        self.time = 0
        self.server = self.enterContext(socket.create_server((HOST, 0)))
        self.server.settimeout(LIMIT_SECONDS)
        self.proxy = self.enterContext(HeldProxy(self.next_time))
        port = int(self.proxy.address.rsplit(":", 1)[1])
        self.client = self.enterContext(socket.create_connection((HOST, port), LIMIT_SECONDS))
        address = f"{HOST}:{self.server.getsockname()[1]}"
        self.client.sendall(f"CONNECT {address} HTTP/1.1\r\nHost: {address}\r\n\r\n".encode())

    # The next time.
    def next_time(self) -> int:
        self.time += 1
        return self.time

    # Requires that the expected bytes come next on the connection.
    def expect(self, connection: socket.socket, expected: bytes) -> None:
        self.assertEqual(expected, connection.recv(len(expected)))

    # The server hears nothing before the release. Then both sides talk through the proxy, which notes the time of each
    # piece of data from the server, and the client sees when the server closes the connection.
    def test_a_connection_waits_for_the_release_and_notes_what_arrives(self) -> None:
        self.server.settimeout(0.2)
        self.assertRaises(TimeoutError, self.server.accept)
        self.server.settimeout(LIMIT_SECONDS)
        self.proxy.release()
        connection = self.enterContext(self.server.accept()[0])
        connection.settimeout(LIMIT_SECONDS)
        self.expect(self.client, ANSWER)
        self.client.sendall(REQUEST)
        self.expect(connection, REQUEST)
        self.assertEqual(1, self.proxy.last_arrival)

        for answer in ANSWERS:
            connection.sendall(answer)
            self.expect(self.client, answer)

        self.assertEqual(3, self.proxy.last_arrival)
        connection.close()
        self.assertEqual(b"", self.client.recv(1))
